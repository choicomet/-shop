"""디스크 DB를 SPARQL로 점검하고 docs/kg_quality_report.md를 갱신한다."""

from pathlib import Path

import pyoxigraph as ox

from build_kg import BASE, PREFIXES
from load_kg import DB, KG, turtle_files

NS = {**PREFIXES, "rdf": "http://www.w3.org/1999/02/22-rdf-syntax-ns#",
      "kgo": "https://example.ac.kr/kg/2026/ontology#", "owl": "http://www.w3.org/2002/07/owl#"}
PFX = "\n".join(f"PREFIX {key}: <{iri}>" for key, iri in NS.items()) + "\n"
OUR = f"""FILTER(isIRI(?s) && STRSTARTS(STR(?s), "{BASE}") &&
          !STRSTARTS(STR(?s), "{BASE}kosh/") && ?s != <{BASE}kosh>)"""
CHECKS = [
    ("Q1", "고아 노드", 0, f"""?s a ?t . {OUR}
        FILTER NOT EXISTS {{ ?s ?p ?o FILTER(isIRI(?o) && ?p NOT IN (rdf:type, prov:wasDerivedFrom)) }}
        FILTER NOT EXISTS {{ ?x ?p ?s FILTER(?p NOT IN (rdf:type, prov:wasDerivedFrom)) }}"""),
    ("Q2", "타입 누락", 0, f"""{{ ?s ?p ?o }} UNION {{ ?x ?p ?s FILTER(isIRI(?s) && ?p != rdf:type) }}
        {OUR} FILTER NOT EXISTS {{ ?s a ?t }}"""),
    ("Q3", "라벨 누락", 84, f"""?s a ?t . {OUR} FILTER(?t NOT IN (schema:Observation,kosh:AreaDongLink,kosh:LegalDongLink))
        FILTER NOT EXISTS {{ ?s rdfs:label|skos:prefLabel ?label }}"""),
    ("Q4", "행정구역 연결키 미보유", 7, f"""?s a/rdfs:subClassOf* kgo:Place . {OUR}
        FILTER NOT EXISTS {{ ?s a/rdfs:subClassOf* kgo:AdministrativeArea }}
        FILTER NOT EXISTS {{ ?s schema:containedInPlace ?area }}
        FILTER NOT EXISTS {{ ?link kosh:linkArea ?s }}"""),
    ("Q5", "출처 누락", 0, f"""?s a ?t . {OUR} FILTER(!STRSTARTS(STR(?s), "{BASE}shoptype/"))
        FILTER NOT EXISTS {{ ?s prov:wasDerivedFrom ?source }}"""),
    ("Q6", "미연결 중복 행정구역 쌍", 0, """?a a schema:AdministrativeArea ; rdfs:label ?name ; schema:containedInPlace ?parent .
        ?b a schema:AdministrativeArea ; rdfs:label ?name ; schema:containedInPlace ?parent .
        FILTER(STR(?a) < STR(?b))
        FILTER NOT EXISTS { ?a dcterms:isReplacedBy|^dcterms:isReplacedBy|owl:sameAs|^owl:sameAs ?b }
        FILTER NOT EXISTS { ?k kosh:linkAdminDong ?a ; kosh:linkLegalDong ?b }
        FILTER NOT EXISTS { ?k2 kosh:linkAdminDong ?b ; kosh:linkLegalDong ?a }"""),
]


def count(store, expr, pattern):
    query = f"SELECT (COUNT({expr}) AS ?n) WHERE {{ {pattern} }}"
    return int(next(store.query(PFX + query))["n"].value)


def grouped_counts(store, var, expr, pattern):
    query = f"SELECT ?{var} (COUNT({expr}) AS ?n) WHERE {{ {pattern} }} GROUP BY ?{var} ORDER BY DESC(?n) ?{var}"
    for row in store.query(PFX + query):
        value = row[var].value
        term = next((key + ":" + value[len(iri):] for key, iri in NS.items() if value.startswith(iri)), value)
        yield f"| `{term}` | {int(row['n'].value):,} |"


def main():
    store = ox.Store.read_only(str(DB))
    lines = ["# 전국 상권 지식그래프 품질 보고서", "", "## Q1~Q6", "",
             "| 코드 | 점검 | 실제 | 규칙 기대 |", "|---|---|---:|---:|"]
    passed = True
    for code, label, expected, pattern in CHECKS:
        n = count(store, "*" if code == "Q6" else "DISTINCT ?s", pattern)
        passed = passed and n == expected
        lines.append(f"| {code} | {label} | {n:,} | {expected:,} |")
        print(code, n, flush=True)
    data = count(store, "*", f"?s ?p ?o . {OUR}")
    entities = count(store, "DISTINCT ?s", f"?s a ?type . {OUR}")
    lines += ["", "Q3의 카드 업종 83개는 17번 원본에 코드만 있다. 코드 이름표를 받으면 확인할 수 있다. 나머지 1개는 법정동 bdong/4159710400 (7번 원본에서 이 코드의 법정동명이 모두 빈칸).",
              "Q4의 7개는 전국 평균, 통합 이전 광주·전남 평균, 서울 도심·강남·영등포신촌·기타 권역이다. R-ONE 통계 단위로 유지했다.",
              "", "## 적재 통계", "",
              f"데이터 {data:,}트리플과 허브·팀 온톨로지·데이터셋 {len(store)-data:,}트리플을 합해 총 **{len(store):,}트리플**이다.",
              f"타입이 있는 데이터 엔티티는 {entities:,}개다. 수업 기준인 엔티티 500개와 트리플 3,000개를 모두 충족한다.",
              "", "### 타입별 노드 수", "", "| 타입 | 서로 다른 주어 |", "|---|---:|"]
    lines.extend(grouped_counts(store, "type", "DISTINCT ?s", "?s a ?type"))
    lines += ["", "### 술어별 트리플 수", "", "| 술어 | 트리플 |", "|---|---:|"]
    lines.extend(grouped_counts(store, "p", "*", "?s ?p ?o"))
    lines += ["", "### 파일별 트리플 수", "", "각 파일을 따로 센 값이다. 여러 파일에 같이 있는 트리플은 DB에서 한 번만 센다.",
              "", "| 파일 | 트리플 |", "|---|---:|"]
    for path in turtle_files():
        individual = ox.Store()
        individual.bulk_load(path=path, format=ox.RdfFormat.TURTLE)
        lines.append(f"| `{path.relative_to(KG.parent).as_posix()}` | {len(individual):,} |")
        del individual
    report = KG.parent / "docs/kg_quality_report.md"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    if not passed or data != 4_343_259:   # 12/05 법정동 연결 18번 더함
        raise SystemExit("규칙 기대값과 다름. 품질 보고서를 확인하세요.")


if __name__ == "__main__":
    main()
