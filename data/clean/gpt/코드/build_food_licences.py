"""저장소 루트에서 python data/clean/gpt/코드/build_food_licences.py 로 실행한다."""

import csv
import runpy
from pathlib import Path
from tempfile import TemporaryDirectory

from build_store_industry import write_graph


RULES = Path("GPT_정제_1204/기준결과_만들기/기준결과_만들기.py")
OUTPUT = Path("data/clean/gpt")
NAMES = ("9번_휴게음식점_동업태수", "10번_일반음식점_동업태수")


def licence_nodes(rows):
    labels = {}
    for row in rows:
        if row["비고"]:
            continue
        industry = row["업태주소"]
        label = row["업태구분명"]
        if labels.setdefault(industry, label) != label:
            raise ValueError(f"같은 업태 주소에 여러 이름: {industry}")
        for key, count, predicate in (
            ("관측값키", "영업중수", "kosh:storeCount"),
            ("관측값키_최근1년", "최근1년허가수", "kosh:openedStoreCount"),
        ):
            yield {
                "@id": row[key],
                "@type": "schema:Observation",
                "schema:observationAbout": {"@id": row["동주소"]},
                "schema:additionalType": {"@id": industry},
                predicate: {"@value": row[count], "@type": "xsd:integer"},
            }
    for industry, label in labels.items():
        yield {"@id": industry, "@type": "skos:Concept", "skos:prefLabel": label}


def main():
    builder = runpy.run_path(str(RULES))
    codes, geometries = builder["load_boundary"]("전국")[2:]
    finder = builder["DongFinder"](codes, geometries)
    stores = builder["read_sbiz"](["지번주소", "행정동코드", "경도", "위도"], "전국")
    corrections = builder["fix_store_dong"](stores, finder, set(codes))
    lots = stores[["지번주소", "동코드8"]].rename(columns={"동코드8": "행정동코드"})
    print(f"7번 주소 대조용 점포 {len(lots):,}행, 동 코드 좌표 재확인 {corrections:,}행", flush=True)
    del stores

    OUTPUT.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=OUTPUT) as tmp:
        stage = Path(tmp)
        builder["licence"]("전국", tmp, finder, lots)
        for name in NAMES:
            path = (stage / f"{name}_정제결과.csv").rename(stage / f"{name}.csv")
            with path.open(encoding="utf-8-sig", newline="") as data:
                write_graph(path.with_suffix(".jsonld"), licence_nodes(csv.DictReader(data)))
        for path in stage.iterdir():
            path.replace(OUTPUT / path.name)


if __name__ == "__main__":
    main()
