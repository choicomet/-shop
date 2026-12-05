"""전국 그래프 요약. pyoxigraph, shapely, pyproj, pyshp 2.x, simplejson 필요.

저장소 루트에서 python kg/load_kg.py 후 python kg/build_graph_json.py를 실행한다.
원본 경로는 정제 규칙 1장의 압축 해제 위치와 같다.
"""

import csv
import json
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from pathlib import Path
from statistics import mean
from tempfile import NamedTemporaryFile

import pyoxigraph as ox
import shapefile
import simplejson
from pyproj import Transformer
from shapely.geometry import shape
from shapely import transform, unary_union

from load_kg import DB, KG

ROOT = KG.parent
BASE = "http://localhost:3333/"
DSET = "https://example.ac.kr/kg/2026/dataset/"
BOUNDARY = ROOT / "shop-data/raw/boundary/HangJeongDong_ver20260701.geojson"
MARKETS = ROOT / "data/raw/rone_trade_area_shp.zip"
STATIONS = ROOT / "data/raw/demand_api/first_run/stations/seoul_stations_raw.csv"
OUTPUT = ROOT / "web/graph.json"


def raw_positions():
    with BOUNDARY.open(encoding="utf-8-sig") as f:
        features = json.load(f)["features"]
    positions = {}
    for feature in features:
        key = "dong/" + feature["properties"]["adm_cd2"][:8]
        if key in positions:
            raise ValueError(f"중복 행정동 경계 {key}")
        pt = shape(feature["geometry"]).representative_point()
        positions[key] = round(pt.y, 6), round(pt.x, 6)

    polygons = defaultdict(list)
    project = Transformer.from_crs(3857, 4326, always_xy=True).transform
    with shapefile.Reader(str(MARKETS), encoding="utf-8") as shp:
        for item in shp.iterShapeRecords(fields=["sec_nm"]):
            name = item.record["sec_nm"].replace("/", "-").replace(" ", "_")
            polygons["area/" + name].append(
                transform(shape(item.shape.__geo_interface__), project, interleaved=False)
            )
    for key, parts in polygons.items():
        pt = unary_union(parts).representative_point()
        positions[key] = pt.y, pt.x

    with STATIONS.open(encoding="utf-8-sig", newline="") as f:
        for row in csv.DictReader(f):
            if row["LAT"] and row["LOT"]:
                key = "station/" + row["BLDN_ID"]
                point = float(row["LAT"]), float(row["LOT"])
                if key in positions and positions[key] != point:
                    raise ValueError(f"서로 다른 역 좌표 {key}")
                positions[key] = point
    return positions


def main():
    store = ox.Store.read_only(str(DB))
    prefix = (KG / "prefixes.sparql").read_text(encoding="utf-8")

    def rows(query):
        for solution in store.query(prefix + "\n" + query):
            yield tuple(v.value.removeprefix(BASE) if v is not None else None for v in solution)

    # A province can have both a R-ONE abbreviation and its administrative label.
    province_names = defaultdict(set)
    for province, address in rows("""SELECT DISTINCT ?p ?address WHERE {
            ?d koad:fullName ?address ; schema:containedInPlace/schema:containedInPlace ?p .
        }"""):
        province_names[province].add(address.split()[0])

    positions = raw_positions()
    nodes, edges = {}, []
    sources = defaultdict(set)
    for key, label, source in rows("""
        SELECT ?s ?label ?source WHERE {
          ?s rdfs:label ?label ; prov:wasDerivedFrom ?source .
          VALUES ?class { schema:AdministrativeArea schema:Place schema:SubwayStation }
          ?s a ?class .
        }"""):
        kind = key.split("/")[0]
        if kind not in {"dong", "sgg", "sido", "area", "station"}:
            continue
        if kind in {"dong", "sgg", "sido"} and source != DSET + "admdong-2026":
            # Keep only administrative areas belonging to the current boundary.
            continue
        if kind == "sido" and label not in province_names[key]:
            continue
        if key in nodes and nodes[key]["label"] != label:
            raise ValueError(f"표시 이름 충돌 {key}")
        nodes[key] = dict(
            id=key,
            label=label,
            type="Place" if kind in {"area", "station"} else "AdministrativeArea",
            areaCode=key[5:] if kind == "dong" else None,
            props={},
        )
        sources[key].add(source.removeprefix(DSET))

    for key, source in rows("""SELECT DISTINCT ?s ?source WHERE {
            ?s prov:wasDerivedFrom ?source ; rdfs:label ?label .
        }"""):
        if key in nodes:
            sources[key].add(source.removeprefix(DSET))

    def put(key, field, value, *datasets):
        if key in nodes:
            nodes[key]["props"][field] = value
            sources[key].update(datasets)

    parents = {}
    for child, parent in rows("SELECT ?c ?p WHERE { ?c schema:containedInPlace ?p }"):
        if child in nodes and parent in nodes:
            parents[child] = parent
            edges.append(
                dict(
                    source=child,
                    target=parent,
                    label="stationIn" if child.startswith("station/") else "locatedIn",
                )
            )
    for area, dong, weight in rows("""SELECT ?a ?d ?w WHERE {
        ?link a kosh:AreaDongLink ; kosh:linkArea ?a ; kosh:linkDong ?d ; kosh:storeCountInArea ?w }
    """):
        edges.append(dict(source=area, target=dong, label="areaDong", weight=int(weight)))
        sources[area].update(("6", "7"))
    for dong, station in rows("SELECT ?d ?s WHERE { ?d kosh:nearStation ?s }"):
        edges.append(dict(source=dong, target=station, label="nearStation"))
    counts = Counter((e["label"], end, e[end]) for e in edges for end in ("source", "target"))
    for (rel, end, key), n in counts.items():
        if rel == "areaDong" and end == "source":
            put(key, "닿은_동수", n, "6", "7")
        if rel == "nearStation":
            put(key, "역세권_역수" if end == "source" else "역세권_동수", n, "16")

    for pred, field, dataset in [
        ("koad:population", "주민수", "12"),
        ("kosh:workerCount", "종사자수", "13"),
        ("dcterms:identifier", "역번호", "16"),
    ]:
        kind = "station/" if dataset == "16" else "dong/"
        for key, val in rows(
            f'SELECT ?s ?v WHERE {{ ?s {pred} ?v FILTER(STRSTARTS(STR(?s), "{BASE}{kind}")) }}'
        ):
            put(key, field, val if dataset == "16" else int(val), dataset)

    # Group each source separately so observations from different datasets cannot multiply each other.
    metrics = {
        "7": [("storeCount", "점포수")],
        "9": [("storeCount", "휴게음식점_영업중"), ("openedStoreCount", "최근1년허가_휴게")],
        "10": [("storeCount", "일반음식점_영업중"), ("openedStoreCount", "최근1년허가_일반")],
        "11": [
            ("storeCount", "서울점포수"),
            ("openedStoreCount", "개업"),
            ("closedStoreCount", "폐업"),
        ],
        "14": [("salesAmount", "매출액"), ("salesCount", "매출건수")],
        "15": [("footTraffic", "유동인구지수")],
        "17": [("cardSalesAmount", "카드매출")],
    }
    for ds, fields in metrics.items():
        for pred, field in fields:
            for key, val in rows(f"""SELECT ?d (SUM(?v) AS ?sum) WHERE {{
                ?obs prov:wasDerivedFrom dset:{ds} ; schema:observationAbout ?d ; kosh:{pred} ?v
                }} GROUP BY ?d"""):
                put(key, field, Decimal(val) if ds == "17" else int(val), ds)

    for field, category in [
        ("카페_점포수", '?cat skos:prefLabel "카페" .'),
        ("한식_점포수", "?cat skos:broader <http://localhost:3333/induty/I201> ."),
    ]:
        for dong, count in rows(f"""SELECT ?d (SUM(?n) AS ?count) WHERE {{
            ?o prov:wasDerivedFrom dset:7 ; schema:observationAbout ?d ;
               schema:additionalType ?cat ; kosh:storeCount ?n .
            ?cat prov:wasDerivedFrom dset:8 .
            {category}
        }} GROUP BY ?d"""):
            if dong.startswith("dong/"):
                put(dong, field, int(count))

    top = defaultdict(list)
    for key, name, count, category in rows("""SELECT ?d ?name ?count ?cat WHERE {
        ?o prov:wasDerivedFrom dset:7 ; schema:observationAbout ?d ; schema:additionalType ?cat ; kosh:storeCount ?count .
        ?cat prov:wasDerivedFrom dset:8 ; skos:prefLabel ?name .
    }"""):
        top[key].append((-int(count), category, name))
    for key, categories in top.items():
        put(
            key,
            "점포수_상위업종",
            [{"업종": name, "수": -n} for n, _, name in sorted(categories)[:5]],
            "7",
            "8",
        )

    for area, shoptype, metric, amount, ds in rows(f"""SELECT ?a ?shop ?metric ?v ?ds WHERE {{
        ?o dcterms:issued "2026Q2" ; schema:observationAbout ?a ; schema:additionalType ?shop ;
           schema:variableMeasured ?metric ; schema:value ?v ; prov:wasDerivedFrom ?ds .
        FILTER(STRSTARTS(STR(?a), "{BASE}area/")) FILTER NOT EXISTS {{ ?o schema:floorLevel ?f }}
    }}"""):
        put(area, shoptype.split("/")[-1] + "_" + metric, Decimal(amount), ds.removeprefix(DSET))

    children = defaultdict(list)
    for key in nodes:
        if key.startswith("dong/"):
            gu = parents[key]
            region = parents[gu]
            put(key, "시도", nodes[region]["label"])
            put(key, "시군구", nodes[gu]["label"])
            children[gu].append(key)
            children[region].append(key)
    for parent, dongs in children.items():
        coords = [positions[key] for key in dongs]
        positions[parent] = tuple(mean(axis) for axis in zip(*coords))
        if parent.startswith("sgg/"):
            put(parent, "시도", nodes[parents[parent]]["label"])
        put(parent, "동수", len(dongs), "admdong-2026")
        shops = [nodes[k]["props"]["점포수"] for k in dongs if "점포수" in nodes[k]["props"]]
        if shops:
            put(parent, "점포수", sum(shops), "7")
    for key, node in nodes.items():
        node["lat"], node["lng"] = positions[key]
        node["sources"] = sorted(
            sources[key], key=lambda s: (not s.isdigit(), int(s) if s.isdigit() else s)
        )
    if any(e["source"] not in nodes or e["target"] not in nodes for e in edges):
        raise ValueError("그래프에 없는 노드로 연결되는 엣지")

    meta = dict(
        team="#shop",
        track="T4 지역경제",
        created=date.today().isoformat(),
        kgTriples=len(store),
        nodeCount=len(nodes),
        edgeCount=len(edges),
        periods={
            "행정동 경계": "2026-07",
            "상권 경계": "2024",
            "상권·동 연결": "2024 상권 경계와 2026-06 점포",
            "역·500m 역세권": "16번 카탈로그 발행일 2026-10-12",
            "주민수": "2026-09",
            "종사자수": "2024",
            "점포수·상위업종": "2026-06",
            "최근1년허가": "2025-11-26 ~ 2026-11-25",
            "임대료·공실률·전환율·서울 점포·매출·유동인구": "2026Q2",
            "경기 카드매출": "2026-04 ~ 2026-06, 표본",
            "인허가 영업중": "2026-11-25 기준",
        },
        notes=[
            "areaCode는 동의 행정동코드 8자리이며 법정동코드 10자리와 구분한다.",
            "2026 경계에 없는 옛 동 6곳과 동에 직접 연결되지 않는 R-ONE 권역·전국·옛 시도 평균은 지도에서 제외했다.",
            "관측과 업종 분류는 노드 속성에 요약했다. 값이 없는 지표는 생략했다.",
            "상위업종 동률은 소분류 IRI 오름차순이다. 임대료 단위는 천원/㎡, 공실률·전환율은 %, 매출액은 원이며 유동인구는 지수다.",
        ],
    )
    payload = dict(
        meta=meta,
        nodes=[nodes[k] for k in sorted(nodes)],
        edges=sorted(edges, key=lambda e: (e["label"], e["source"], e["target"])),
    )
    OUTPUT.parent.mkdir(exist_ok=True)
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=OUTPUT.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            simplejson.dump(payload, f, ensure_ascii=False, use_decimal=True, separators=(",", ":"))
            f.write("\n")
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    temp.replace(OUTPUT)
    print(f"{len(nodes):,}개 노드, {len(edges):,}개 엣지, {OUTPUT.stat().st_size:,}바이트")


if __name__ == "__main__":
    main()
