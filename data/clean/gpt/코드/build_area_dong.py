"""저장소 루트에서 python data/clean/gpt/코드/build_area_dong.py 로 실행한다."""

import csv
import json
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory


RULES = Path("GPT_정제_1204")
OUTPUT = Path("data/clean/gpt")
BOUNDARY = "6부속_행정동경계"
LINK = "6번_상권동연결"
CONTEXT = {
    "@base": "http://localhost:3333/",
    "schema": "http://schema.org/",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "koad": "http://vocab.datahub.kr/def/administrative-division/",
    "kosh": "http://localhost:3333/kosh/",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}


def administrative_nodes(rows):
    districts = {}
    provinces = {}
    for row in rows:
        district, province = row["시군구주소"], row["시도주소"]
        yield {
            "@id": row["동주소"],
            "@type": "schema:AdministrativeArea",
            "rdfs:label": row["동이름"],
            "koad:divisionCode": row["adm_cd2"],
            "kosh:sgisCode": row["adm_cd"],
            "koad:fullName": row["adm_nm"],
            "schema:containedInPlace": {"@id": district},
        }
        districts[district] = row["sggnm"], province
        provinces[province] = row["sidonm"]
    for district, (label, province) in districts.items():
        yield {
            "@id": district,
            "@type": "schema:AdministrativeArea",
            "rdfs:label": label,
            "schema:containedInPlace": {"@id": province},
        }
    for province, label in provinces.items():
        yield {"@id": province, "@type": "schema:AdministrativeArea", "rdfs:label": label}


def link_nodes(rows):
    for row in rows:
        yield {
            "@id": row["연결주소"],
            "@type": "kosh:AreaDongLink",
            "kosh:linkDong": {"@id": row["동주소"]},
            "kosh:linkArea": {"@id": row["상권주소"]},
            "kosh:storeCountInArea": {"@type": "xsd:integer", "@value": row["점포수"]},
        }


def main():
    builder = runpy.run_path(str(RULES / "기준결과_만들기" / "기준결과_만들기.py"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as tmp:
        stage = Path(tmp)
        builder["boundary_table"]("전국", tmp)
        codes, geometries = builder["load_boundary"]("전국")[2:]
        finder = builder["DongFinder"](codes, geometries)
        stores = builder["read_sbiz"](["행정동코드", "경도", "위도"], "전국")
        corrections = builder["fix_store_dong"](stores, finder, set(codes))
        print(f"전국 점포 {len(stores):,}행, 좌표 재확인 대상 {corrections:,}행", flush=True)
        builder["area_link"]("전국", tmp, finder, codes, geometries, stores)

        for name, make_nodes in ((BOUNDARY, administrative_nodes), (LINK, link_nodes)):
            path = (stage / f"{name}_정제결과.csv").rename(stage / f"{name}.csv")
            with path.open(encoding="utf-8-sig", newline="") as source:
                graph = list(make_nodes(csv.DictReader(source)))
            with path.with_suffix(".jsonld").open("w", encoding="utf-8", newline="\n") as out:
                json.dump({"@context": CONTEXT, "@graph": graph}, out, ensure_ascii=False, indent=2)
                out.write("\n")
        for path in stage.iterdir():
            path.replace(OUTPUT / path.name)


if __name__ == "__main__":
    main()
