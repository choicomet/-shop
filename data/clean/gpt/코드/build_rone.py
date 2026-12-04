"""저장소 루트에서 python data/clean/gpt/코드/build_rone.py 로 실행한다."""

import csv
import json
import runpy
import shutil
import tempfile
from pathlib import Path


RULES = Path("GPT_정제_1204")
REFERENCE = RULES / "기준결과"
OUTPUT = Path("data/clean/gpt")
OLD = "옛동_대응표"
CONTEXT = {
    "@base": "http://localhost:3333/",
    "schema": "http://schema.org/",
    "dcterms": "http://purl.org/dc/terms/",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#",
    "xsd": "http://www.w3.org/2001/XMLSchema#",
}


def check_source_headers():
    # 데이터 행을 읽기 전에 R-ONE 통계 열만 있는지 검사한다.
    required = set("STATBL_ID DTACYCLE_CD WRTTIME_IDTFR_ID GRP_ID GRP_NM "
                   "CLS_ID CLS_NM ITM_ID ITM_NM DTA_VAL UI_NM GRP_FULLNM "
                   "CLS_FULLNM ITM_FULLNM WRTTIME_DESC".split())
    for metric in ("rent", "floor", "vacancy", "convrate"):
        for suffix in ("", "_mid", "_coll"):
            path = Path("data/raw") / f"rone_{metric}{suffix}_raw.csv"
            with path.open(encoding="utf-8-sig", newline="") as stream:
                names = next(csv.reader(stream))
            if (set(names) - {"상가유형", "통계종류"} != required
                    or len(names) != len(set(names))):
                raise ValueError(f"예상한 R-ONE 열과 다름: {path}")


def rone_nodes(rows, floor):
    places = {}
    for row in rows:
        if floor and row["값상태"] != "정상":
            continue
        place = row["대상주소"]
        label = row["GRP_FULLNM" if floor else "CLS_FULLNM"]
        if places.setdefault(place, label) != label:
            raise ValueError(f"한 장소 주소에 여러 이름: {place}")
        node = {
            "@id": row["관측값키"],
            "@type": "schema:Observation",
            "dcterms:identifier": row["STATBL_ID"],
            "dcterms:issued": row["분기"],
            "schema:observationAbout": {"@id": place},
            "schema:additionalType": {"@id": "shoptype/" + row["상가유형"]},
            "schema:variableMeasured": row["ITM_NM"],
            "schema:unitText": row["UI_NM"],
        }
        if row["DTA_VAL"] != "":
            node["schema:value"] = {"@value": row["DTA_VAL"], "@type": "xsd:decimal"}
        if floor:
            node["schema:floorLevel"] = row["CLS_NM"]
        yield node
    for place, label in places.items():
        yield {"@id": place, "@type": "schema:Place", "rdfs:label": label}


def old_dong_nodes(rows):
    nodes = {}
    for row in rows:
        if row["관계"] == "이름만 바뀜":
            continue
        old = row["옛동주소"]
        node = nodes.setdefault(old, {
            "@id": old,
            "@type": "schema:AdministrativeArea",
            "rdfs:label": row["옛동이름"],
            "dcterms:isReplacedBy": [],
        })
        node["dcterms:isReplacedBy"].append({"@id": row["새동주소"]})
    return nodes.values()


def write_graph(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        rows = csv.DictReader(stream)
        nodes = (old_dong_nodes(rows) if path.stem == OLD
                 else rone_nodes(rows, "값상태" in rows.fieldnames))
        with path.with_suffix(".jsonld").open("w", encoding="utf-8", newline="\n") as out:
            out.write('{"@context": ' + json.dumps(CONTEXT, ensure_ascii=False) + ',\n"@graph": [\n')
            for i, node in enumerate(nodes):
                if i:
                    out.write(",\n")
                out.write(json.dumps(node, ensure_ascii=False))
            out.write("\n]}\n")


def main():
    check_source_headers()
    builder = runpy.run_path(str(RULES / "기준결과_만들기" / "기준결과_만들기.py"))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT) as tmp:
        stage = Path(tmp)
        builder["rone"]("전국", tmp)
        for path in stage.glob("*_정제결과.csv"):
            path.rename(stage / (path.name.removesuffix("_정제결과.csv") + ".csv"))
        shutil.copyfile(REFERENCE / f"{OLD}_정제결과.csv", stage / f"{OLD}.csv")
        for path in sorted(stage.glob("*.csv")):
            write_graph(path)
        for path in sorted(stage.iterdir()):
            path.replace(OUTPUT / path.name)


if __name__ == "__main__":
    main()
