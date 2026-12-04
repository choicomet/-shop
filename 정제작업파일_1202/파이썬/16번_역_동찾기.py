# -*- coding: utf-8 -*-
# 16번 역사마스터 (조준영 담당): 역이 있는 동과 500m 역세권 동을 찾음
# 결과 1: 16번_역_동.csv (BLDN_ID, BLDN_NM, 동코드8)  서울·경기 밖 역은 빠짐
# 결과 2: 16번_동_역세권.csv (동코드8, BLDN_ID)       역 반경 500m 원에 닿는 동 모두
# 실행: 저장소 맨 위 폴더에서  python 파이썬\16번_역_동찾기.py
import os
import pandas as pd
from shapely.geometry import Point
from shapely.ops import transform
from shapely.strtree import STRtree
from pyproj import Transformer
from 공통_지도 import load_dongs, DongFinder, OUT_DIR

SRC = "data/raw/demand_api/first_run/stations/seoul_stations_raw.csv"
codes, geoms = load_dongs()
finder = DongFinder(codes, geoms)
st = pd.read_csv(SRC, dtype=str, keep_default_na=False)
st["동코드8"] = finder.find_many(st["LOT"].tolist(), st["LAT"].tolist())
inside = st[st["동코드8"] != ""]
print("역", len(st), "/ 서울·경기 안", len(inside), "/ 밖", len(st) - len(inside))

# 500m: 거리를 미터로 재려고 EPSG:5179(미터 단위 좌표)로 바꿔서 원을 그림
tm = Transformer.from_crs(4326, 5179, always_xy=True).transform
g5179 = [transform(tm, g) for g in geoms]
tree = STRtree(g5179)
rows = []
for _, r in inside.iterrows():
    c = transform(tm, Point(float(r["LOT"]), float(r["LAT"]))).buffer(500)
    for j in tree.query(c, predicate="intersects"):
        rows.append((codes[j], r["BLDN_ID"]))
near = pd.DataFrame(rows, columns=["동코드8", "BLDN_ID"]).drop_duplicates()

os.makedirs(OUT_DIR, exist_ok=True)
o1 = os.path.join(OUT_DIR, "16번_역_동.csv"); o2 = os.path.join(OUT_DIR, "16번_동_역세권.csv")
inside[["BLDN_ID", "BLDN_NM", "동코드8"]].to_csv(o1, index=False, encoding="utf-8-sig")
near.to_csv(o2, index=False, encoding="utf-8-sig")
print("저장:", o1, len(inside), "/", o2, len(near), "행, 역세권 동", near["동코드8"].nunique())
