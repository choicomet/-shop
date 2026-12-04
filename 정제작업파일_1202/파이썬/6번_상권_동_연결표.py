# -*- coding: utf-8 -*-
# 6번 상권 구획도 (최해성 담당): 상권 다각형 안 7번 점포를 동별로 세서 연결표 CSV를 만듦
# 결과 칸: 동코드8, 상권, 점포수   (상권 밖 점포는 세지 않음, 11/27 결정)
# 실행: 저장소 맨 위 폴더에서  python 파이썬\6번_상권_동_연결표.py
import os, zipfile, tempfile, glob
import pandas as pd, shapefile
from shapely.geometry import shape, Point
from shapely.ops import transform, unary_union
from shapely.strtree import STRtree
from pyproj import Transformer
from 공통_지도 import load_dongs, DongFinder, read_sbiz, fix_store_dong, OUT_DIR

SHP_ZIP = "data/raw/rone_trade_area_shp.zip"

codes, geoms = load_dongs()
finder = DongFinder(codes, geoms)
region = unary_union(geoms)

# 1) 상권 다각형: EPSG:3857 → 위경도(EPSG:4326), 서울·경기에 걸치는 것만, 같은 이름은 하나로 합침
tmp = tempfile.mkdtemp()
zipfile.ZipFile(SHP_ZIP).extractall(tmp)
r = shapefile.Reader(glob.glob(os.path.join(tmp, "*.shp"))[0], encoding="utf-8")
names = [f[0] for f in r.fields[1:]]
tr = Transformer.from_crs(3857, 4326, always_xy=True).transform
polys = {}
for sr, rec in zip(r.shapes(), r.records()):
    p = transform(tr, shape(sr.__geo_interface__))
    if p.intersects(region):
        polys.setdefault(rec[names.index("sec_nm")], []).append(p)
polys = {k: unary_union(v) for k, v in polys.items()}
print("서울·경기에 걸치는 상권:", len(polys))

# 2) 7번 점포(서울·경기)와 동코드8 (2026 경계에 없는 코드는 좌표로 다시 찾음)
st = read_sbiz(["상가업소번호", "행정동코드", "경도", "위도"])
nfix = fix_store_dong(st, finder, set(codes))
print("점포", len(st), "/ 좌표로 동을 다시 찾은 점포", nfix)

# 3) 점포가 어느 상권 다각형 안인지 (point-in-polygon)
area_names = list(polys)
tree = STRtree([polys[k] for k in area_names])

P = [Point(float(x), float(y)) for x, y in zip(st["경도"], st["위도"])]
pi, gi = tree.query(P, predicate="within")
link = pd.DataFrame({"동코드8": st["동코드8"].values[pi], "상권": [area_names[j] for j in gi]})
link = link[link["동코드8"] != ""]
link = link.groupby(["동코드8", "상권"]).size().reset_index(name="점포수")

os.makedirs(OUT_DIR, exist_ok=True)
out = os.path.join(OUT_DIR, "6번_상권_동_연결표.csv")
link.to_csv(out, index=False, encoding="utf-8-sig")
print("저장:", out, "행", len(link), "/ 동", link["동코드8"].nunique(), "/ 상권", link["상권"].nunique(),
      "/ 상권 안 점포 합", int(link["점포수"].sum()))
