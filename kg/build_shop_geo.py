"""전국 경계 원본에서 웹 지도용 시도별 고리를 만든다."""

import json
import sys
from collections import defaultdict
from pathlib import Path

import shapely
from shapely.geometry import shape
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parents[1]
SHOP = ROOT / "web/shop"
SOURCE = ROOT / "shop-data/raw/boundary/HangJeongDong_ver20260701.geojson"
TOLERANCE = 0.0003  # 약 30m


def main():
    dongs = {
        d["id"]: d["sido"].split("/")[1]
        for d in json.loads((SHOP / "summary.json").read_bytes())["dongs"]
    }
    source = Path(sys.argv[1]) if len(sys.argv) > 1 else SOURCE
    features = json.loads(source.read_bytes())["features"]
    # 동마다 따로 줄이면 이웃 동과 붙은 선이 서로 다르게 줄어 어긋난다.
    # 전체를 한 덩어리(커버리지)로 줄여서 맞닿은 선은 두 동이 같은 점을 쓰게 한다.
    simplified = shapely.coverage_simplify([shape(f["geometry"]) for f in features], TOLERANCE)
    provinces = defaultdict(dict)
    for feature, geom in zip(features, simplified):
        key = "dong/" + feature["properties"]["adm_cd2"][:8]
        province = provinces[dongs[key]]
        if key in province:
            raise ValueError(f"경계 중복: {key}")
        rings = []
        for polygon in geom.geoms if geom.geom_type == "MultiPolygon" else [geom]:
            polygon = orient(polygon)
            for ring in [polygon.exterior, *polygon.interiors]:
                coords = [[round(x, 5), round(y, 5)] for x, y in ring.coords]
                if len(set(map(tuple, coords))) >= 3:
                    rings.append(coords)
        if not rings:
            raise ValueError(f"경계 고리 없음: {key}")
        province[key] = rings
    assert set(dongs) == {key for province in provinces.values() for key in province}
    payloads = {
        s: json.dumps(data, separators=(",", ":")).encode()
        for s, data in provinces.items()
    }
    sizes = [len(raw) for raw in payloads.values()]
    if max(sizes) > 3_000_000 or sum(sizes) > 25_000_000:
        raise ValueError(f"경계 파일 크기 확인: 최대 {max(sizes)}, 합계 {sum(sizes)}")
    output = SHOP / "geo"
    output.mkdir(exist_ok=True)
    for sido, raw in sorted(payloads.items()):
        (output / f"{sido}.json").write_bytes(raw)
        print(sido, len(provinces[sido]), len(raw))
    print("총 바이트", sum(sizes))


if __name__ == "__main__":
    main()
