"""저장소 루트에서 python data/clean/gpt/코드/build_store_industry.py 로 실행한다."""

import csv
import json
import runpy
from itertools import groupby
from pathlib import Path
from tempfile import TemporaryDirectory


OUTPUT = Path("data/clean/gpt")
RULES = Path("GPT_정제_1204/기준결과_만들기/기준결과_만들기.py")
STORE = "7번_상가정보_동업종점포수"
INDUSTRY = "8번_업종코드"
CONTEXT = {
    "@base": "http://localhost:3333/",
    "schema": "http://schema.org/",
    "dcterms": "http://purl.org/dc/terms/",
    "kosh": "http://localhost:3333/kosh/",
    "skos": "http://www.w3.org/2004/02/skos/core#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}


def write_graph(path, nodes):
    with path.open("x", encoding="utf-8", newline="\n") as out:
        out.write('{"@context": ' + json.dumps(CONTEXT) + ',\n"@graph": [\n')
        for index, node in enumerate(nodes):
            if index:
                out.write(",\n")
            out.write(json.dumps(node, ensure_ascii=False))
        out.write("\n]}\n")


def observation(row):
    return {
        "@id": row["관측값키"],
        "@type": "schema:Observation",
        "schema:observationAbout": {"@id": row["동주소"]},
        "schema:additionalType": {"@id": row["업종주소"]},
        "kosh:storeCount": {"@value": row["점포수"], "@type": "xsd:integer"},
        "dcterms:issued": "2026Q2",
    }


def concepts(rows):
    nodes = {}
    for row in rows:
        for level, parent in (("대", None), ("중", "대"), ("소", "중")):
            iri = row[level + "분류주소"]
            node = {
                "@id": iri,
                "@type": "skos:Concept",
                "skos:notation": row[level + "분류코드"],
                "skos:prefLabel": row[level + "분류명"],
            }
            if parent:
                node["skos:broader"] = {"@id": row[parent + "분류주소"]}
            if nodes.setdefault(iri, node) != node:
                raise ValueError(f"업종 주소에 연결된 코드·명칭·상위 분류가 다름: {iri}")
    return nodes.values()


def main():
    builder = runpy.run_path(str(RULES))
    _, features, codes, geometries = builder["load_boundary"]("전국")
    provinces = {f["properties"]["sido"]: f["properties"]["sidonm"] for f in features}
    finder = builder["DongFinder"](codes, geometries)
    stores = builder["read_sbiz"](["행정동코드", "상권업종소분류코드", "경도", "위도"], "전국")
    corrections = builder["fix_store_dong"](stores, finder, set(codes))
    print(f"전국 점포 {len(stores):,}행, 동 코드 좌표 재확인 {corrections:,}행", flush=True)

    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as tmp:
        stage = Path(tmp)
        builder["store_count"](tmp, stores)
        builder["induty"](tmp)
        for name in (STORE, INDUSTRY):
            (stage / f"{name}_정제결과.csv").rename(stage / f"{name}.csv")
        with (stage / f"{STORE}.csv").open(encoding="utf-8-sig", newline="") as stream:
            # store_count는 행정동코드, 소분류코드 순서로 집계한다.
            for sido, rows in groupby(csv.DictReader(stream), lambda r: r["행정동코드"][:2]):
                path = stage / f"{STORE}_{provinces[sido]}.jsonld"
                write_graph(path, map(observation, rows))
        with (stage / f"{INDUSTRY}.csv").open(encoding="utf-8-sig", newline="") as stream:
            write_graph(stage / f"{INDUSTRY}.jsonld", concepts(csv.DictReader(stream)))
        for path in stage.iterdir():
            path.replace(OUTPUT / path.name)


if __name__ == "__main__":
    main()
