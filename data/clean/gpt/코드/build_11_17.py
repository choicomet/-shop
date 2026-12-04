"""저장소 루트에서 python data/clean/gpt/코드/build_11_17.py 로 실행한다."""

import csv
import runpy
from collections import defaultdict
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd

from build_store_industry import OUTPUT, RULES, write_graph


SEOUL_STORES = "11번_서울점포"
POPULATION = "12번_주민인구"
WORKERS = "13번_사업체종사자"
SALES = "14번_서울매출"
FOOT = "15번_서울유동인구"
STATIONS = "16번_역_동"
NEAR = "16번_동_역세권"
CARD = "17번_경기카드매출"
POPULATION_IRI = "http://vocab.datahub.kr/def/administrative-division/population"
LABEL = "http://www.w3.org/2000/01/rdf-schema#label"

# (RDF 속성, CSV 열). 유동인구의 여섯 시간대도 총계와 별개로 유지한다.
MEASURES = {
    SEOUL_STORES: [("storeCount", "전체_점포_수"), ("franchiseStoreCount", "프랜차이즈_점포_수"),
                   ("openedStoreCount", "개업_점포_수"), ("closedStoreCount", "폐업_점포_수")],
    SALES: [("salesAmount", "당월_매출_금액"), ("salesCount", "당월_매출_건수")],
    FOOT: [("footTraffic", "총_유동인구_수")] + [
        (f"time{a}to{b}FootTraffic", f"시간대_{a}_{b}_유동인구_수")
        for a, b in (("00", "06"), ("06", "11"), ("11", "14"), ("14", "17"), ("17", "21"), ("21", "24"))
    ],
    CARD: [("cardSalesAmount", "매출금액")],
}


def observations(name, rows):
    concepts = {}
    for r in rows:
        node = {
            "@id": r["관측값키"], "@type": "schema:Observation",
            "schema:observationAbout": {"@id": r["동주소"]},
            "dcterms:issued": "2026Q2" if name == CARD else r["분기"],
        }
        for predicate, column in MEASURES[name]:
            if r[column] != "":
                node["kosh:" + predicate] = {
                    "@type": "xsd:decimal" if name == CARD else "xsd:integer",
                    "@value": r[column],
                }
        if "업종주소" in r:
            iri = r["업종주소"]
            node["schema:additionalType"] = {"@id": iri}
            concept = {"@id": iri, "@type": "skos:Concept"}
            if name == CARD:
                concept["skos:notation"] = r["업종코드"]
            else:
                concept["skos:notation"] = r["서비스_업종_코드"]
                concept["skos:prefLabel"] = r["서비스_업종_코드_명"]
            if concepts.setdefault(iri, concept) != concept:
                raise ValueError(f"업종코드·이름 불일치: {iri}")
        yield node
    yield from concepts.values()


def graph_nodes(name, rows):
    if name in MEASURES:
        yield from observations(name, rows)
    elif name in (POPULATION, WORKERS):
        population = name == POPULATION
        predicate, column = (POPULATION_IRI, "계") if population else ("kosh:workerCount", "tot_worker")
        for r in rows:
            if r["동주소"] and r[column] != "" and not (population and r["비고"]):
                yield {"@id": r["동주소"], predicate: {"@type": "xsd:integer", "@value": r[column]}}
    elif name == STATIONS:
        for r in rows:
            yield {
                "@id": r["역주소"], "@type": "schema:SubwayStation",
                "dcterms:identifier": r["BLDN_ID"], LABEL: r["BLDN_NM"],
                "schema:containedInPlace": {"@id": r["동주소"]},
            }
    elif name == NEAR:
        by_dong = defaultdict(list)
        for r in rows:
            by_dong[r["동주소"]].append({"@id": r["역주소"]})
        for dong, stations in by_dong.items():
            yield {"@id": dong, "kosh:nearStation": stations}
    else:
        raise ValueError(name)


def main():
    builder = runpy.run_path(str(RULES))
    # 앞선 차수에서 생성한 6부속 표와 같은 2026-07 경계 원본을 사용한다.
    boundary = pd.read_csv(OUTPUT / "6부속_행정동경계.csv", dtype=str, keep_default_na=False)
    codes, geometries = builder["load_boundary"]("전국")[2:]
    with TemporaryDirectory(dir=OUTPUT) as tmp:
        stage = Path(tmp)
        builder["seoul"](tmp, boundary)
        builder["population"]("전국", tmp, boundary)
        builder["company"]("전국", tmp, boundary)
        builder["stations"](tmp, builder["DongFinder"](codes, geometries), codes, geometries)
        builder["card"](tmp, boundary)
        for name in (SEOUL_STORES, POPULATION, WORKERS, SALES, FOOT, STATIONS, NEAR, CARD):
            path = (stage / f"{name}_정제결과.csv").rename(stage / f"{name}.csv")
            with path.open(encoding="utf-8-sig", newline="") as source:
                write_graph(path.with_suffix(".jsonld"), graph_nodes(name, csv.DictReader(source)))
        for path in stage.iterdir():
            path.replace(OUTPUT / path.name)


if __name__ == "__main__":
    main()
