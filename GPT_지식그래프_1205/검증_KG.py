"""지식그래프 결과 검증 (GPT_지식그래프_규칙_v1.md 기준).

저장소 루트에서:  python GPT_지식그래프_1205/검증_KG.py  [--결과 검증결과_KG.md]
필요: Python 3.9 이상, pyoxigraph 0.5 이상(JSON-LD 읽기), rdflib.

하는 일
  1. 파일: 있어야 할 파일이 있는지, Turtle로 읽히는지, 100MB를 넘는 파일이 없는지
  2. 온톨로지: 교재 10장 검증(C1~C5) + 규칙서 4장 표(허브 연결 문장, kosh 용어의 domain·range·label·comment)
  3. 분류·데이터셋 노드: shoptype 3개, 데이터셋 노드(규칙서 5장 표)
  4. 내용: 정제 JSON-LD(data/clean/gpt) 트리플이 하나도 빠지거나 바뀌지 않았는지,
     instances/links 나누기, prov:wasDerivedFrom 붙이기가 규칙대로인지 (정확히 같은지 비교)
  5. 그래프 DB: Oxigraph에 전부 넣고 트리플 수, 허브 상속 질의, 품질 점검 Q1~Q6
  6. (있으면) kg/queries.sparql 10개가 실행되는지, (있으면) web/graph.json 형식
"""
import argparse
import glob
import json
import os
import re
import sys
import time
from collections import Counter, defaultdict

import pyoxigraph as ox
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, OWL, XSD

ROOT = os.getcwd()
HERE = os.path.dirname(os.path.abspath(__file__))
B = "http://localhost:3333/"
KOSH = Namespace(B + "kosh/")
KGO = Namespace("https://example.ac.kr/kg/2026/ontology#")
SCHEMA = Namespace("http://schema.org/")
SKOS = Namespace("http://www.w3.org/2004/02/skos/core#")
DCT = Namespace("http://purl.org/dc/terms/")
PROV = Namespace("http://www.w3.org/ns/prov#")
DS = "https://example.ac.kr/kg/2026/dataset/"
MAX_MB = 100

# ---- 규칙서 4장: 허브에 잇는 문장 (ontology.ttl 에 그대로 있어야 함)
ALIGN = [
    (SCHEMA.Observation, RDFS.subClassOf, KGO.Observation),
    (SCHEMA.Place, RDFS.subClassOf, KGO.Place),
    (SCHEMA.AdministrativeArea, RDFS.subClassOf, KGO.AdministrativeArea),
    (SCHEMA.SubwayStation, RDFS.subClassOf, SCHEMA.Place),
    (KOSH.AreaDongLink, RDFS.subClassOf, KGO.Observation),
    (SCHEMA.observationAbout, RDFS.subPropertyOf, KGO.observedAt),
    (SCHEMA.additionalType, RDFS.subPropertyOf, KGO.hasCategory),
    (SCHEMA.containedInPlace, RDFS.subPropertyOf, KGO.locatedIn),
    (KOSH.linkDong, RDFS.subPropertyOf, KGO.observedAt),
    (KOSH.linkArea, RDFS.subPropertyOf, KGO.observedAt),
]
# 있으면 안 되는 문장 (이유는 규칙서 4장)
FORBID = [
    (KOSH.nearStation, RDFS.subPropertyOf, KGO.nearby),
    (URIRef("http://vocab.datahub.kr/def/administrative-division/divisionCode"), RDFS.subPropertyOf, KGO.areaCode),
    (SKOS.Concept, RDFS.subClassOf, KGO.Category),
]
# ---- 규칙서 4장: kosh 용어 (domain, range)
O, A, L, ST = SCHEMA.Observation, SCHEMA.AdministrativeArea, KOSH.AreaDongLink, SCHEMA.SubwayStation
TERMS = {
    "storeCount": (O, XSD.integer), "franchiseStoreCount": (O, XSD.integer),
    "openedStoreCount": (O, XSD.integer), "closedStoreCount": (O, XSD.integer),
    "salesAmount": (O, XSD.integer), "salesCount": (O, XSD.integer),
    "cardSalesAmount": (O, XSD.decimal), "footTraffic": (O, XSD.integer),
    "time00to06FootTraffic": (O, XSD.integer), "time06to11FootTraffic": (O, XSD.integer),
    "time11to14FootTraffic": (O, XSD.integer), "time14to17FootTraffic": (O, XSD.integer),
    "time17to21FootTraffic": (O, XSD.integer), "time21to24FootTraffic": (O, XSD.integer),
    "workerCount": (A, XSD.integer), "sgisCode": (A, XSD.string),
    "nearStation": (A, ST), "storeCountInArea": (L, XSD.integer),
    "linkDong": (L, A), "linkArea": (L, SCHEMA.Place),
}
C3_EXPECTED = {t for t in TERMS if t not in ("linkDong", "linkArea")} | {"storeCountInLegalDong"}   # 법정동 연결 v1: 숫자 속성이라 허브 정렬 없음 (storeCountInArea 와 같음)
SHOPTYPE = {B + "shoptype/소규모": "소규모 상가", B + "shoptype/중대형": "중대형 상가", B + "shoptype/집합": "집합 상가"}
NEW_DS = ["rone-mid", "rone-coll", "17", "admdong-2026"]
LINK_PRED = {B + "kosh/nearStation", str(DCT.isReplacedBy)}


def dsets(name):
    """규칙서 5장 표: 정제 파일 이름 → 데이터셋 번호."""
    if name.startswith("중대형_"):
        return ["rone-mid"]
    if name.startswith("집합_"):
        return ["rone-coll"]
    if name.startswith("6부속"):
        return ["admdong-2026"]
    if name.startswith("6번"):
        return ["6", "7"]
    if name.startswith("옛동"):
        return ["12"]
    if name.startswith("18번"):   # 법정동 연결 규칙 v1: 7번 원본에서 나옴 → 출처 dset:7
        return ["7"]
    return [re.match(r"(\d+)번", name).group(1)]


out_lines = []


def say(s=""):
    print(s, flush=True)
    out_lines.append(s)


problems = []


def bad(msg):
    problems.append(msg)
    say("  - ❌ " + msg)


def ok(msg):
    say("  - ✅ " + msg)


def rel(p):
    return os.path.relpath(p, ROOT)


def load_ttl_rdflib(path):
    g = Graph()
    g.parse(path, format="turtle")
    return g


def ox_triples(path, fmt):
    with open(path, "rb") as fh:
        return [t for t in ox.parse(fh, fmt, base_iri=B)]


def key(t):
    return (t.subject.value if not isinstance(t.subject, ox.BlankNode) else "_:" + t.subject.value,
            t.predicate.value, str(t.object))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--결과", default=None, help="보고서를 쓸 md 경로")
    args = ap.parse_args()
    t0 = time.time()
    say("# 지식그래프 검증 결과")
    say()
    say(f"- 기준 규칙: GPT_지식그래프_1205/GPT_지식그래프_규칙_v1.md")

    # ---------------- 1. 파일
    say("\n## 1. 파일")
    need = ["kg/kgo_hub.ttl", "kg/ontology.ttl", "kg/validate_ontology.py", "kg/categories.ttl",
            "kg/datasets.ttl", "kg/links.ttl", "kg/build_kg.py", "kg/load_kg.py", "kg/serve_sparql.py",
            "kg/quality_check.py", "docs/kg_quality_report.md"]
    for f in need:
        if not os.path.exists(os.path.join(ROOT, f)):
            bad(f"{f} 없음")
    clean = sorted(glob.glob(os.path.join(ROOT, "data/clean/gpt/*.jsonld")))
    names = [os.path.basename(p)[:-7] for p in clean]
    inst_files = sorted(glob.glob(os.path.join(ROOT, "kg/instances/*.ttl")))
    inst_names = [os.path.basename(p)[:-4] for p in inst_files]
    if sorted(inst_names) != sorted(names):
        bad(f"kg/instances/ 파일 이름이 정제 JSON-LD {len(names)}개와 다름: 빠짐 {sorted(set(names)-set(inst_names))}, 더 있음 {sorted(set(inst_names)-set(names))}")
    else:
        ok(f"kg/instances/ {len(inst_files)}개 = 정제 JSON-LD {len(names)}개와 이름이 같음")
    big = []
    for p in glob.glob(os.path.join(ROOT, "kg/**/*"), recursive=True) + glob.glob(os.path.join(ROOT, "web/**/*"), recursive=True):
        if os.path.isfile(p) and "oxigraph_db" not in p and os.path.getsize(p) > MAX_MB * 1e6:
            big.append(f"{rel(p)} {os.path.getsize(p)/1e6:.0f}MB")
    if big:
        bad("100MB 넘는 파일(GitHub에 못 올림): " + ", ".join(big))
    else:
        ok("100MB 넘는 파일 없음")
    gi = os.path.join(ROOT, ".gitignore")
    if not (os.path.exists(gi) and "oxigraph_db" in open(gi, encoding="utf-8").read()):
        bad(".gitignore 에 kg/oxigraph_db/ 가 없음 (DB 폴더는 커밋하지 않음)")
    if problems and any("없음" in p for p in problems if p.startswith("kg/ontology") or p.startswith("kg/links")):
        finish(t0, args)
        return

    # ---------------- 2. 온톨로지
    say("\n## 2. 온톨로지 (kg/ontology.ttl)")
    hub_given = load_ttl_rdflib(os.path.join(HERE, "kgo_hub_교재발췌.ttl"))
    hub = load_ttl_rdflib(os.path.join(ROOT, "kg/kgo_hub.ttl"))
    if len(hub) != len(hub_given) or set(hub) != set(hub_given):
        say(f"  - ⚠️ kg/kgo_hub.ttl 이 교재 발췌본과 다름 ({len(hub)} / {len(hub_given)} 트리플). 강의 원본을 받아 바꾼 것이면 괜찮음")
    else:
        ok("kg/kgo_hub.ttl = 교재 발췌본 그대로")
    team = load_ttl_rdflib(os.path.join(ROOT, "kg/ontology.ttl"))
    g = hub + team
    hub_terms = {s for s in hub.subjects() if str(s).startswith(str(KGO))}
    errors, warns = [], []
    local = lambda u: str(u).split("#")[-1].split("/")[-1]
    all_terms = set(g.subjects()) | set(g.predicates()) | {o for o in g.objects() if isinstance(o, URIRef)}
    for t in all_terms:
        if str(t).startswith(str(KGO)) and t not in hub_terms:
            errors.append(f"[C1] 허브에 없는 kgo 용어: {t}")
    team_classes = set(team.subjects(RDF.type, RDFS.Class)) | set(team.subjects(RDF.type, OWL.Class))
    team_props = set(team.subjects(RDF.type, RDF.Property)) | set(team.subjects(RDF.type, OWL.DatatypeProperty)) | set(team.subjects(RDF.type, OWL.ObjectProperty))

    def reaches_hub(node, pred, seen=None):
        seen = seen or set()
        if node in seen:
            return False
        seen.add(node)
        for parent in g.objects(node, pred):
            if parent in hub_terms or reaches_hub(parent, pred, seen):
                return True
        return False

    for c in sorted(team_classes):
        if not reaches_hub(c, RDFS.subClassOf):
            errors.append(f"[C2] 허브에 연결되지 않은 고아 클래스: {local(c)}")
    c3 = set()
    for p in sorted(team_props):
        if not reaches_hub(p, RDFS.subPropertyOf):
            warns.append(f"[C3] 허브 프로퍼티 미연결: {local(p)}")
            c3.add(local(p))
    for p in sorted(team_props):
        if not list(team.objects(p, RDFS.domain)):
            errors.append(f"[C4] rdfs:domain 누락: {local(p)}")
        if not list(team.objects(p, RDFS.range)):
            errors.append(f"[C4] rdfs:range 누락: {local(p)}")
    for t in sorted(team_classes | team_props):
        if not list(team.objects(t, RDFS.label)):
            errors.append(f"[C5] rdfs:label 누락: {local(t)}")
        if not list(team.objects(t, RDFS.comment)):
            warns.append(f"[C5] rdfs:comment 누락: {local(t)}")
    say(f"  - 교재 검증: 허브 {len(hub)} / 팀 {len(team)} 트리플, 클래스 {len(team_classes)}개, 프로퍼티 {len(team_props)}개, 오류 {len(errors)}건, 경고 {len(warns)}건")
    for e in errors:
        bad(e)
    if c3 != C3_EXPECTED:
        bad(f"C3 경고 목록이 규칙서와 다름: 더 있음 {sorted(c3 - C3_EXPECTED)}, 빠짐 {sorted(C3_EXPECTED - c3)}")
    else:
        ok(f"C3 경고 {len(c3)}건 = 규칙서 4장에 적은 '허브에 안 잇는 용어'와 같음")
    other_warn = [w for w in warns if not w.startswith("[C3]")]
    for w in other_warn:
        bad(w)
    # 규칙서 표
    onto_iri = URIRef(B + "kosh")
    if (onto_iri, RDF.type, OWL.Ontology) not in team:
        bad("온톨로지 머리 <http://localhost:3333/kosh> a owl:Ontology 없음")
    if (onto_iri, OWL.imports, URIRef("https://example.ac.kr/kg/2026/ontology")) not in team:
        bad("owl:imports 허브 없음")
    if not list(team.objects(onto_iri, OWL.versionInfo)):
        bad("owl:versionInfo 없음")
    miss = [f"{local(s)} {local(p)} {local(o)}" for s, p, o in ALIGN if (s, p, o) not in team]
    if miss:
        bad("허브에 잇는 문장 빠짐: " + "; ".join(miss))
    else:
        ok(f"허브에 잇는 문장 {len(ALIGN)}개 모두 있음")
    extra = [f"{local(s)} {local(p)} {local(o)}" for s, p, o in FORBID if (s, p, o) in team]
    if extra:
        bad("있으면 안 되는 문장: " + "; ".join(extra))
    for name, (dom, rng) in TERMS.items():
        t = KOSH[name]
        doms, rngs = set(team.objects(t, RDFS.domain)), set(team.objects(t, RDFS.range))
        if doms != {dom} or rngs != {rng}:
            bad(f"kosh:{name} domain/range 가 표와 다름: {sorted(map(local, doms))} / {sorted(map(local, rngs))} (표: {local(dom)} / {local(rng)})")
        labs = [l for l in team.objects(t, RDFS.label) if isinstance(l, Literal) and l.language == "ko"]
        coms = [l for l in team.objects(t, RDFS.comment) if isinstance(l, Literal) and l.language == "ko"]
        if not labs or not coms:
            bad(f"kosh:{name} 에 한글(@ko) label·comment 가 없음")
    if (KOSH.AreaDongLink, RDF.type, RDFS.Class) not in team:
        bad("kosh:AreaDongLink a rdfs:Class 없음")
    team_terms = {str(s)[len(str(KOSH)):] for s in team.subjects() if str(s).startswith(str(KOSH))}
    unknown = team_terms - set(TERMS) - {"AreaDongLink", "LegalDongLink", "linkAdminDong", "linkLegalDong", "storeCountInLegalDong"}   # 뒤 4개 = 법정동 연결 규칙 v1
    if unknown:
        bad(f"규칙서에 없는 kosh 용어를 만듦: {sorted(unknown)}")
    if not [p for p in problems if "온톨로지" in p or "kosh" in p or "[C" in p or "허브" in p]:
        ok("규칙서 4장 표(domain·range·label·comment)와 같음")

    # ---------------- 3. 분류·데이터셋 노드
    say("\n## 3. 분류(categories.ttl)·데이터셋(datasets.ttl) 노드")
    cat = load_ttl_rdflib(os.path.join(ROOT, "kg/categories.ttl"))
    for iri, lab in SHOPTYPE.items():
        u = URIRef(iri)
        if (u, RDF.type, SKOS.Concept) not in cat or (u, SKOS.prefLabel, Literal(lab, lang="ko")) not in cat:
            bad(f"{iri} 에 skos:Concept 타입이나 skos:prefLabel \"{lab}\"@ko 가 없음")
    if len(set(cat.subjects())) != 3:
        bad(f"categories.ttl 주어가 3개가 아님: {len(set(cat.subjects()))}")
    else:
        ok("shoptype 분류 3개")
    dsg = load_ttl_rdflib(os.path.join(ROOT, "kg/datasets.ttl"))
    orig = load_ttl_rdflib(os.path.join(HERE, "datasets_team_원본.ttl"))
    used = sorted({d for n in names for d in dsets(n)}, key=lambda x: (not x.isdigit(), int(x) if x.isdigit() else 0, x))
    for d in used:
        u = URIRef(DS + d)
        if (u, RDF.type, KGO.Dataset) not in dsg:
            bad(f"데이터셋 노드 dset:{d} a kgo:Dataset 없음")
        if not list(dsg.objects(u, DCT.title)):
            bad(f"dset:{d} 에 dct:title 없음")
    for s, p, o in orig:
        if (s, p, o) not in dsg:
            bad(f"datasets_team_원본.ttl 의 문장이 바뀌거나 빠짐: {local(s)} {local(p)} {o}")
            break
    for d in ["admdong-2026"]:
        u = URIRef(DS + d)
        for p in (DCT.license, DCT.source):
            if list(dsg.objects(u, p)):
                bad(f"dset:{d} 에 {local(p)} 를 넣음 (출처·라이선스 자동 추정 금지, 비워 둠)")
    if not [p for p in problems if "dset" in p or "datasets" in p]:
        ok(f"데이터셋 노드 {len(used)}개 (원본 카탈로그 문장 그대로 + 새 노드 {', '.join(NEW_DS)})")

    # ---------------- 4. 내용 (정제 JSON-LD 와 정확히 비교)
    say("\n## 4. 내용: 정제 JSON-LD → instances / links")
    prov = PROV.wasDerivedFrom
    exp_inst, exp_link = {}, set()
    exp_prov = set()
    allC = set()
    for p, n in zip(clean, names):
        ts = ox_triples(p, ox.RdfFormat.JSON_LD)
        inst = set()
        subs = set()
        for t in ts:
            k = key(t)
            allC.add(k)
            subs.add(k[0])
            if (k[0].startswith(B + "link/") or k[1] in LINK_PRED) and not n.startswith("18번"):
                exp_link.add(k)
            else:
                inst.add(k)
        for s in subs:
            for d in dsets(n):
                pk = (s, str(prov), f"<{DS}{d}>")
                exp_prov.add(pk)
                if s.startswith(B + "link/") and not n.startswith("18번"):   # 18번 연결은 자기 인스턴스 파일에 둠
                    exp_link.add(pk)
                else:
                    inst.add(pk)
        exp_inst[n] = inst
    say(f"  - 정제 JSON-LD {len(clean)}개: 서로 다른 트리플 {len(allC):,}개 (파일끼리 겹치는 동·시군구 노드는 하나로 합쳐짐)")
    got_all = set()
    for p, n in zip(inst_files, inst_names):
        got = {key(t) for t in ox_triples(p, ox.RdfFormat.TURTLE)}
        got_all |= got
        e = exp_inst.get(n, set())
        if got != e:
            bad(f"instances/{n}.ttl: 있어야 할 {len(e):,} / 들어 있는 {len(got):,} / 빠진 {len(e-got):,} / 규칙에 없는 {len(got-e):,} 예: {sorted(e-got)[:1] or sorted(got-e)[:1]}")
    gl = {key(t) for t in ox_triples(os.path.join(ROOT, "kg/links.ttl"), ox.RdfFormat.TURTLE)}
    if gl != exp_link:
        bad(f"links.ttl: 있어야 할 {len(exp_link):,} / 들어 있는 {len(gl):,} / 빠진 {len(exp_link-gl):,} / 규칙에 없는 {len(gl-exp_link):,} 예: {sorted(exp_link-gl)[:1] or sorted(gl-exp_link)[:1]}")
    else:
        ok(f"links.ttl {len(gl):,} 트리플 = 규칙과 같음 (상권-동 연결 노드, 역세권, 옛 동 → 새 동, 그 출처)")
    union = got_all | gl
    lost = allC - union
    if lost:
        bad(f"정제 JSON-LD 트리플 {len(lost):,}개가 KG에 없음 (바뀌었거나 빠짐) 예: {sorted(lost)[:2]}")
    else:
        ok(f"정제 JSON-LD 트리플 {len(allC):,}개가 하나도 빠지거나 바뀌지 않음")
    provs = {k for k in union if k[1] == str(prov)}
    if provs != exp_prov:
        bad(f"prov:wasDerivedFrom: 있어야 할 {len(exp_prov):,} / 들어 있는 {len(provs):,} / 빠진 {len(exp_prov-provs):,} / 규칙에 없는 {len(provs-exp_prov):,}")
    else:
        ok(f"prov:wasDerivedFrom {len(provs):,}개 = 규칙과 같음")
    if not [p for p in problems if p.startswith("instances/")]:
        ok(f"instances/ {len(inst_files)}개 파일 모두 규칙과 같음 (합 {len(got_all):,} 서로 다른 트리플)")

    # ---------------- 5. 그래프 DB 적재 + 품질 점검
    say("\n## 5. 그래프 DB (Oxigraph) 적재와 품질 점검")
    st = ox.Store()
    t1 = time.time()
    for p in ["kg/categories.ttl"] + [rel(x) for x in inst_files] + ["kg/links.ttl"]:
        with open(os.path.join(ROOT, p), "rb") as fh:
            st.bulk_load(fh, ox.RdfFormat.TURTLE, base_iri=B)
    n_data = len(st)
    for p in ["kg/kgo_hub.ttl", "kg/ontology.ttl", "kg/datasets.ttl"]:
        with open(os.path.join(ROOT, p), "rb") as fh:
            st.bulk_load(fh, ox.RdfFormat.TURTLE, base_iri=B)
    n_all = len(st)
    say(f"  - 적재 {n_all:,} 트리플 (데이터 {n_data:,} + 허브·온톨로지·데이터셋 {n_all-n_data:,}), {time.time()-t1:.0f}초")
    PFX = """PREFIX rdf:<http://www.w3.org/1999/02/22-rdf-syntax-ns#> PREFIX rdfs:<http://www.w3.org/2000/01/rdf-schema#>
PREFIX schema:<http://schema.org/> PREFIX kosh:<http://localhost:3333/kosh/> PREFIX kgo:<https://example.ac.kr/kg/2026/ontology#>
PREFIX skos:<http://www.w3.org/2004/02/skos/core#> PREFIX prov:<http://www.w3.org/ns/prov#> PREFIX dcterms:<http://purl.org/dc/terms/>
PREFIX owl:<http://www.w3.org/2002/07/owl#> """

    def one(q):
        r = list(st.query(PFX + q))
        return int(r[0][0].value) if r else 0

    def rows(q, n=3):
        return [" | ".join("" if v is None else v.value.replace(B, "") for v in r) for r in list(st.query(PFX + q))[:n]]

    places = one("SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE { ?s a/rdfs:subClassOf* kgo:Place }")
    areas = one("SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE { ?s a/rdfs:subClassOf* kgo:AdministrativeArea }")
    say(f"  - 허브 상속 질의 `?s a/rdfs:subClassOf* kgo:Place` {places:,}개, kgo:AdministrativeArea {areas:,}개")
    if places == 0 or areas == 0:
        bad("허브 상속 질의 결과가 0건 (온톨로지 연결 문장 확인)")
    INST = f"FILTER(STRSTARTS(STR(?s), '{B}') && !STRSTARTS(STR(?s), '{B}kosh'))"
    REL = "FILTER(isIRI(?o) && ?p NOT IN (rdf:type, prov:wasDerivedFrom))"
    Q = {
        "Q1 고아 노드 (타입은 있는데 다른 노드와 잇는 선이 하나도 없음)":
            f"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {{ ?s a ?t . {INST} FILTER NOT EXISTS {{ ?s ?p ?o . {REL} }} FILTER NOT EXISTS {{ ?x ?p2 ?s . FILTER(?p2 NOT IN (rdf:type, prov:wasDerivedFrom)) }} }}",
        "Q2 타입 누락 (우리 주소의 노드인데 rdf:type 없음)":
            f"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {{ {{ ?s ?p ?o }} UNION {{ ?x ?p ?s . FILTER(isIRI(?s) && ?p != rdf:type) }} {INST} FILTER NOT EXISTS {{ ?s a ?t }} }}",
        "Q3 라벨 누락 (관측·연결 노드 빼고 rdfs:label·skos:prefLabel 없음)":
            f"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {{ ?s a ?t . {INST} FILTER(?t NOT IN (schema:Observation, kosh:AreaDongLink, kosh:LegalDongLink)) FILTER NOT EXISTS {{ ?s rdfs:label|skos:prefLabel ?l }} }}",
        "Q4 연결키 미보유 (장소인데 어느 행정구역과도 이어지지 않음)":
            f"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {{ ?s a/rdfs:subClassOf* kgo:Place . {INST} FILTER NOT EXISTS {{ ?s a/rdfs:subClassOf* kgo:AdministrativeArea }} FILTER NOT EXISTS {{ ?s schema:containedInPlace ?a }} FILTER NOT EXISTS {{ ?l kosh:linkArea ?s }} }}",
        "Q5 출처 누락 (타입 있는 노드인데 prov:wasDerivedFrom 없음)":
            f"SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE {{ ?s a ?t . {INST} FILTER(!STRSTARTS(STR(?s), '{B}shoptype/')) FILTER NOT EXISTS {{ ?s prov:wasDerivedFrom ?d }} }}",
        "Q6 미연결 중복 후보 (같은 이름·같은 상위 행정구역인데 다른 노드, 대응 관계 없음)":
            "SELECT (COUNT(*) AS ?n) WHERE { ?a a schema:AdministrativeArea ; rdfs:label ?l ; schema:containedInPlace ?p . ?b a schema:AdministrativeArea ; rdfs:label ?l ; schema:containedInPlace ?p . FILTER(STR(?a) < STR(?b)) FILTER NOT EXISTS { ?a dcterms:isReplacedBy|owl:sameAs|^dcterms:isReplacedBy|^owl:sameAs ?b } FILTER NOT EXISTS { ?k kosh:linkAdminDong ?a ; kosh:linkLegalDong ?b } FILTER NOT EXISTS { ?k2 kosh:linkAdminDong ?b ; kosh:linkLegalDong ?a } }",
    }
    SAMPLE = {
        "Q1": f"SELECT DISTINCT ?s WHERE {{ ?s a ?t . {INST} FILTER NOT EXISTS {{ ?s ?p ?o . {REL} }} FILTER NOT EXISTS {{ ?x ?p2 ?s . FILTER(?p2 NOT IN (rdf:type, prov:wasDerivedFrom)) }} }} LIMIT 3",
        "Q3": f"SELECT DISTINCT ?s WHERE {{ ?s a ?t . {INST} FILTER(?t NOT IN (schema:Observation, kosh:AreaDongLink, kosh:LegalDongLink)) FILTER NOT EXISTS {{ ?s rdfs:label|skos:prefLabel ?l }} }} LIMIT 3",
        "Q4": f"SELECT DISTINCT ?s ?l WHERE {{ ?s a/rdfs:subClassOf* kgo:Place . {INST} FILTER NOT EXISTS {{ ?s a/rdfs:subClassOf* kgo:AdministrativeArea }} FILTER NOT EXISTS {{ ?s schema:containedInPlace ?a }} FILTER NOT EXISTS {{ ?x kosh:linkArea ?s }} OPTIONAL {{ ?s rdfs:label ?l }} }} LIMIT 6",
        "Q6": "SELECT ?a ?b ?l WHERE { ?a a schema:AdministrativeArea ; rdfs:label ?l ; schema:containedInPlace ?p . ?b a schema:AdministrativeArea ; rdfs:label ?l ; schema:containedInPlace ?p . FILTER(STR(?a) < STR(?b)) FILTER NOT EXISTS { ?a dcterms:isReplacedBy|owl:sameAs|^dcterms:isReplacedBy|^owl:sameAs ?b } FILTER NOT EXISTS { ?k kosh:linkAdminDong ?a ; kosh:linkLegalDong ?b } FILTER NOT EXISTS { ?k2 kosh:linkAdminDong ?b ; kosh:linkLegalDong ?a } } LIMIT 3",
    }
    say("")
    say("| 점검 | 건수 | 기대 | 예 |")
    say("|---|---|---|---|")
    for name, q in Q.items():
        code = name[:2]
        n = one(q)
        exp = EXPECTED_Q.get(code)
        ex = "; ".join(rows(SAMPLE[code])) if code in SAMPLE and n else ""
        mark = "" if exp is None or n == exp else " ❌"
        say(f"| {name} | {n:,}{mark} | {'' if exp is None else f'{exp:,}'} | {ex} |")
        if exp is not None and n != exp:
            problems.append(f"{code} 건수 {n} (기대 {exp})")
    say("")
    say("  - 기대 건수의 이유: 규칙서 8장 표")
    if n_data != EXPECTED_DATA:
        bad(f"데이터 트리플 수 {n_data:,} (기대 {EXPECTED_DATA:,})")
    else:
        ok(f"데이터 트리플 수(instances + links + categories) = 기대 {EXPECTED_DATA:,}")

    # ---------------- 6. 질의·graph.json (있으면)
    qp = os.path.join(ROOT, "kg/queries.sparql")
    if os.path.exists(qp):
        say("\n## 6. kg/queries.sparql")
        text = open(qp, encoding="utf-8").read()
        pre = ""
        pp = os.path.join(ROOT, "kg/prefixes.sparql")
        if os.path.exists(pp):
            pre = open(pp, encoding="utf-8").read()
        blocks = [b.strip() for b in text.split("### ---") if b.strip() and re.search(r"\bSELECT|\bASK|\bCONSTRUCT", b, re.I)]
        say(f"  - 질의 {len(blocks)}개 (10개여야 함)")
        if len(blocks) != 10:
            bad(f"질의가 {len(blocks)}개")
        hops2 = 0
        for i, b in enumerate(blocks, 1):
            body = b if re.search(r"^\s*PREFIX", b, re.I | re.M) else pre + "\n" + b
            title = next((l.strip("# ").strip() for l in b.splitlines() if l.strip().startswith("#")), "")
            t2 = time.time()
            try:
                res = list(st.query(body))
                n = len(res)
                tag = "" if n else " ❌ 0건"
                if not n:
                    problems.append(f"질의 {i} 결과 0건")
                say(f"  - {title or i} → {n:,}행, {time.time()-t2:.1f}초{tag}")
            except Exception as e:
                bad(f"질의 {i} 실행 오류: {str(e)[:200]}")
            if re.search(r"홉\s*:\s*[2-9]", b):
                hops2 += 1
        if hops2 < 3:
            bad(f"'# 홉: 2' 이상 표시된 질의가 {hops2}개 (3개 이상이어야 함)")
    gp = os.path.join(ROOT, "web/graph.json")
    if os.path.exists(gp):
        say("\n## 7. web/graph.json")
        d = json.load(open(gp, encoding="utf-8"))
        ids = {n.get("id") for n in d.get("nodes", [])}
        miss_f = [n for n in d.get("nodes", []) if not {"id", "label", "type"} <= set(n)]
        dangling = [e for e in d.get("edges", []) if e.get("source") not in ids or e.get("target") not in ids]
        say(f"  - 노드 {len(ids):,}, 엣지 {len(d.get('edges', [])):,}, 타입 {dict(Counter(n.get('type') for n in d.get('nodes', [])))}")
        if miss_f:
            bad(f"id·label·type 이 없는 노드 {len(miss_f)}개")
        if dangling:
            bad(f"없는 노드를 가리키는 엣지 {len(dangling)}개")
        # 규칙서 10-1 표
        pre = Counter(i.split("/")[0] for i in ids if i)
        for k, v in {"dong": 3558, "sgg": 256, "sido": 16, "area": 368, "station": 784}.items():
            if pre.get(k, 0) != v:
                bad(f"{k}/ 노드 {pre.get(k, 0):,}개 (규칙 {v:,})")
        extra_pre = set(pre) - {"dong", "sgg", "sido", "area", "station"}
        if extra_pre:
            bad(f"규칙에 없는 종류의 노드: {sorted(extra_pre)}")
        el = Counter(e.get("label") for e in d.get("edges", []))
        for k, v in {"locatedIn": 3814, "stationIn": 784, "areaDong": 1056, "nearStation": 2623}.items():
            if el.get(k, 0) != v:
                bad(f"엣지 {k} {el.get(k, 0):,}개 (규칙 {v:,})")
        nopos = [n["id"] for n in d.get("nodes", []) if not isinstance(n.get("lat"), (int, float)) or not isinstance(n.get("lng"), (int, float))]
        if nopos:
            bad(f"lat·lng 가 없는 노드 {len(nopos)}개 예: {nopos[:3]}")
        pop = {r[0].value.replace(B, ""): int(r[1].value) for r in st.query(PFX + "SELECT ?d ?p WHERE { ?d <http://vocab.datahub.kr/def/administrative-division/population> ?p }")}
        stores = {r[0].value.replace(B, ""): int(r[1].value) for r in st.query(PFX + f"SELECT ?d (SUM(?c) AS ?n) WHERE {{ ?o schema:observationAbout ?d ; kosh:storeCount ?c FILTER(STRSTARTS(STR(?o), '{B}obs/store/')) }} GROUP BY ?d")}
        wrong = []
        for n in d.get("nodes", []):
            if not str(n.get("id", "")).startswith("dong/"):
                continue
            pr = n.get("props", {})
            for keyname, ref in (("주민수", pop), ("점포수", stores)):
                kgv = ref.get(n["id"])
                gv = pr.get(keyname)
                if (kgv is None) != (gv is None) or (kgv is not None and int(gv) != kgv):
                    wrong.append(f"{n['id']} {keyname} {gv} (KG {kgv})")
        if wrong:
            bad(f"동 props 가 KG 값과 다른 곳 {len(wrong)}개 예: {wrong[:3]}")
        else:
            ok("동 props 주민수·점포수가 KG 값과 모두 같음")
    finish(t0, args)


def finish(t0, args):
    say("\n## 결론")
    if problems:
        say(f"- ❌ 고칠 것 {len(problems)}건 (위 ❌ 줄)")
    else:
        say("- ✅ 규칙과 똑같아요.")
    say(f"- 걸린 시간 {time.time()-t0:.0f}초")
    if args.결과:
        with open(args.결과, "w", encoding="utf-8") as fh:
            fh.write("\n".join(out_lines) + "\n")


# 기대값 (Claude가 규칙대로 만든 참고 출력으로 잰 값, 2026-12-05)
# 정제 3,597,540 + prov 690,369 + shoptype 6 = 4,287,915
EXPECTED_DATA = 4_343_259   # 12/05 법정동 연결(18번, 읍면동 단위) 더함: 4,287,915 + 55,344
# Q3 84 = 17번 card/ 업종 83(원본에 이름 없음) + 18번 bdong/4159710400 1(7번 원본에 법정동명이 빈칸), Q4 7 = nation/KR, sido/29·46(옛 광주·전남), region/서울 권역 4 (규칙서 8장)
EXPECTED_Q = {"Q1": 0, "Q2": 0, "Q3": 84, "Q4": 7, "Q5": 0, "Q6": 0}

if __name__ == "__main__":
    main()
