"""Turtle을 모두 읽은 뒤 로컬 Oxigraph 저장소를 교체한다."""

from pathlib import Path
from tempfile import TemporaryDirectory

import pyoxigraph as ox

KG = Path(__file__).resolve().parent
DB = KG / "oxigraph_db"
PLACE_COUNT = """
PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>
PREFIX kgo: <https://example.ac.kr/kg/2026/ontology#>
SELECT (COUNT(DISTINCT ?s) AS ?n) WHERE { ?s a/rdfs:subClassOf* kgo:Place }
"""


def turtle_files():
    instances = sorted((KG / "instances").glob("*.ttl"))
    legal = KG / "instances/18번_행정동_법정동.ttl"
    if legal not in instances or len(instances) != 43:
        raise ValueError("기존 인스턴스 42개와 18번 법정동 연결 파일이 필요합니다.")
    return [KG / name for name in ("kgo_hub.ttl", "ontology.ttl", "categories.ttl", "datasets.ttl")] + instances + [KG / "links.ttl"]


def main():
    with TemporaryDirectory(dir=KG) as tmp:
        new, previous = Path(tmp) / "new", Path(tmp) / "previous"
        store = ox.Store(str(new))
        for path in turtle_files():
            store.bulk_load(path=path, format=ox.RdfFormat.TURTLE)
        total = len(store)
        places = next(store.query(PLACE_COUNT))["n"].value
        store.flush()
        del store
        if DB.exists():
            DB.rename(previous)
        try:
            new.rename(DB)
        except OSError:
            if previous.exists():
                previous.rename(DB)
            raise
    print(f"전체 {total:,} 트리플, kgo:Place 계열 {int(places):,}개")


if __name__ == "__main__":
    main()
