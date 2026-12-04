"""규칙 v1.2 §7-1의 어휘, 상속, 선언 요건을 검사한다."""

from pathlib import Path

from rdflib import Graph, URIRef
from rdflib.namespace import RDF, RDFS

KG_DIR = Path(__file__).resolve().parent
HUB_PREFIX = "https://example.ac.kr/kg/2026/ontology#"


def findings(hub, team):
    combined = hub + team
    defined = {iri for iri in hub.subjects() if isinstance(iri, URIRef) and iri.startswith(HUB_PREFIX)}
    referenced = {term for triple in combined for term in triple
                  if isinstance(term, URIRef) and term.startswith(HUB_PREFIX)}
    for term in sorted(referenced - defined):
        yield "오류", "C1", term, "허브에 정의가 없습니다"

    kinds = (
        (RDFS.Class, RDFS.subClassOf, "오류", "C2"),
        (RDF.Property, RDFS.subPropertyOf, "경고", "C3"),
    )
    declarations = set()
    for kind, relation, severity, check in kinds:
        for term in sorted(set(team.subjects(RDF.type, kind))):
            declarations.add(term)
            if defined.isdisjoint(combined.objects(term, relation * "+")):
                yield severity, check, term, "상속 경로가 허브에 닿지 않습니다"
            if kind == RDF.Property:
                for field in (RDFS.domain, RDFS.range):
                    if (term, field, None) not in team:
                        yield "오류", "C4", term, f"{field} 선언이 필요합니다"

    for term in sorted(declarations):
        for field, severity in ((RDFS.label, "오류"), (RDFS.comment, "경고")):
            if (term, field, None) not in team:
                yield severity, "C5", term, f"{field} 값이 필요합니다"


def main():
    hub = Graph().parse(KG_DIR / "kgo_hub.ttl", format="turtle")
    team = Graph().parse(KG_DIR / "ontology.ttl", format="turtle")
    issues = list(findings(hub, team))
    errors = sum(level == "오류" for level, *_ in issues)
    classes = len(set(team.subjects(RDF.type, RDFS.Class)))
    properties = len(set(team.subjects(RDF.type, RDF.Property)))
    print(f"허브 {len(hub)} / 팀 {len(team)} 트리플, 클래스 {classes}개, 프로퍼티 {properties}개, "
          f"오류 {errors}건, 경고 {len(issues) - errors}건")
    for level, check, term, message in issues:
        print(f"{level} {check} {term} — {message}")
    return int(errors > 0)


if __name__ == "__main__":
    raise SystemExit(main())
