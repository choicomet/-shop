"""정제 JSON-LD를 Turtle로 옮기고 규칙 4~6장의 분류·출처를 추가한다."""

import json
import re
from pathlib import Path
from tempfile import TemporaryDirectory

import pyoxigraph as ox
from rdflib import Graph, URIRef
from rdflib.namespace import DCTERMS

KG = Path(__file__).resolve().parent
ROOT = KG.parent
RULES = ROOT / "GPT_지식그래프_1205"
BASE = "http://localhost:3333/"
PREFIXES = {
    "schema": "http://schema.org/",
    "kosh": BASE + "kosh/",
    "dcterms": "http://purl.org/dc/terms/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "koad": "http://vocab.datahub.kr/def/administrative-division/",
    "prov": "http://www.w3.org/ns/prov#",
    "dset": "https://example.ac.kr/kg/2026/dataset/",
}
PROV = ox.NamedNode(PREFIXES["prov"] + "wasDerivedFrom")
LINK_PREDICATES = {
    ox.NamedNode(PREFIXES["kosh"] + "nearStation"),
    ox.NamedNode(PREFIXES["dcterms"] + "isReplacedBy"),
}


def dataset_ids(name):
    prefix = name.split("_", 1)[0]
    special = {"6번": ("6", "7"), "6부속": ("admdong-2026",), "옛동": ("12",),
               "중대형": ("rone-mid",), "집합": ("rone-coll",)}
    if prefix in special:
        return special[prefix]
    match = re.fullmatch(r"(\d+)번", prefix)
    if not match or int(match[1]) not in (*range(1, 5), *range(7, 18)):
        raise ValueError(f"5-2절에 없는 파일: {name}")
    return (match[1],)


def instance_triples(path, links):
    sources = [ox.NamedNode(PREFIXES["dset"] + n) for n in dataset_ids(path.stem)]
    seen = set()
    for quad in ox.parse(path=path, format=ox.RdfFormat.JSON_LD, base_iri=BASE):
        s, p, o = quad.subject, quad.predicate, quad.object
        if not isinstance(s, ox.NamedNode) or not isinstance(quad.graph_name, ox.DefaultGraph):
            raise ValueError(f"정제 입력의 주어 또는 그래프 형식 확인 필요: {path.name}")
        link_subject = s.value.startswith(BASE + "link/")
        if s not in seen:
            seen.add(s)
            for source in sources:
                provenance = ox.Triple(s, PROV, source)
                if link_subject:
                    links.add(provenance)
                else:
                    yield provenance
        triple = ox.Triple(s, p, o)
        if link_subject or p in LINK_PREDICATES:
            links.add(triple)
        else:
            yield triple


def write_catalog(stage):
    original = (RULES / "datasets_team_원본.ttl").read_bytes()
    catalog = Graph().parse(data=original, format="turtle")
    first = URIRef(PREFIXES["dset"] + "1")
    source = catalog.value(first, DCTERMS.source, any=False).n3()
    license_text = catalog.value(first, DCTERMS.license, any=False).n3()
    additions = []
    for identifier, label in (("rone-mid", "중대형"), ("rone-coll", "집합")):
        ids = []
        for metric in ("임대료", "층별임대료", "공실률", "전환율"):
            path = ROOT / "정제작업파일_1202" / f"{label}_{metric}.json"
            step = json.loads(path.read_bytes())[0]
            facet, = (f for f in step["engineConfig"]["facets"] if f["columnName"] == "STATBL_ID")
            selection, = facet["selection"]
            value = selection["v"]["v"]
            if not re.fullmatch(r"T\d+", value):
                raise ValueError(path.name)
            ids.append(f'"{value}"')
        additions.append(f'''dset:{identifier} a kgo:Dataset ;
    dct:title "한국부동산원 상업용부동산 임대동향조사 {label} 상가 (임대료·층별 임대료·공실률·전환율)" ;
    dct:publisher "한국부동산원" ;
    dct:source {source} ;
    dct:license {license_text} ;
    dct:identifier {", ".join(ids)} ;
    dct:issued "2026-12-01"^^xsd:date .''')
    additions.extend(['''dset:17 a kgo:Dataset ;
    dct:title "경기도_데이터분석 카드매출 행정동 집계" ;
    dct:publisher "경기도" ;
    dct:source "https://www.data.go.kr/data/15151650/fileData.do" .''',
                      '''dset:admdong-2026 a kgo:Dataset ;
    dct:title "행정동 경계 HangJeongDong_ver20260701.geojson" ;
    dct:description "2026-07 기준 전국 3,558개 행정동 경계. 출처·라이선스는 팀 확인 후 기입"@ko .'''])
    (stage / "datasets.ttl").write_bytes(original + ("\n\n" + "\n\n".join(additions) + "\n").encode())


LEGAL_STEM = "18번_행정동_법정동"


def write_legal_instance(destination):
    """18번의 법정동과 연결 관측은 같은 인스턴스 파일에 둔다."""
    source = ROOT / "data/clean/gpt" / (LEGAL_STEM + ".jsonld")
    origin = ox.NamedNode(PREFIXES["dset"] + "7")
    def triples():
        seen = set()
        for q in ox.parse(path=source, format=ox.RdfFormat.JSON_LD, base_iri=BASE):
            if q.subject not in seen:
                seen.add(q.subject)
                yield ox.Triple(q.subject, PROV, origin)
            yield ox.Triple(q.subject, q.predicate, q.object)
    ox.serialize(triples(), destination, ox.RdfFormat.TURTLE, prefixes=PREFIXES)


def main():
    files = sorted((ROOT / "data/clean/gpt").glob("*.jsonld"))
    files = [p for p in files if p.stem != LEGAL_STEM]
    if len(files) != 42:
        raise ValueError(f"정제 파일 수 확인 필요: {len(files)}")
    with TemporaryDirectory(dir=KG) as tmp:
        stage = Path(tmp)
        (stage / "instances").mkdir()
        write_legal_instance(stage / "instances" / (LEGAL_STEM + ".ttl"))
        write_catalog(stage)
        categories = ['@prefix skos: <http://www.w3.org/2004/02/skos/core#> .', '']
        for name in ("소규모", "중대형", "집합"):
            categories.append(f'<{BASE}shoptype/{name}> a skos:Concept ; skos:prefLabel "{name} 상가"@ko .')
        (stage / "categories.ttl").write_text("\n".join(categories) + "\n", encoding="utf-8")
        links = set()
        for path in files:
            target = stage / "instances" / (path.stem + ".ttl")
            ox.serialize(instance_triples(path, links), target, ox.RdfFormat.TURTLE, prefixes=PREFIXES)
        ox.serialize(sorted(links, key=str), stage / "links.ttl", ox.RdfFormat.TURTLE, prefixes=PREFIXES)
        (KG / "instances").mkdir(exist_ok=True)
        for path in sorted(stage.rglob("*.ttl")):
            path.replace(KG / path.relative_to(stage))
        print(f"정제 파일 {len(files) + 1}개 변환, links.ttl 트리플 {len(links):,}개")


if __name__ == "__main__":
    main()
