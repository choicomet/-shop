"""전국 경계 원본에서 웹 지도용 시도별 고리를 만든다."""

import json
from collections import defaultdict
from pathlib import Path

from shapely.geometry import shape
from shapely.geometry.polygon import orient

ROOT = Path(__file__).resolve().parents[1]
SHOP = ROOT / "web/shop"
SOURCE = ROOT / "shop-data/raw/boundary/HangJeongDong_ver20260701.geojson"


def main():
    dongs = {
        d["id"]: d["sido"].split("/")[1]
        for d in json.loads((SHOP / "summary.json").read_bytes())["dongs"]
    }
    provinces = defaultdict(dict)
    for feature in json.loads(SOURCE.read_bytes())["features"]:
        key = "dong/" + feature["properties"]["adm_cd2"][:8]
        province = provinces[dongs[key]]
        if key in province:
            raise ValueError(f"경계 중복: {key}")
        geom = shape(feature["geometry"]).simplify(0.0003, preserve_topology=True)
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
