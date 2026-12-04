# -*- coding: utf-8 -*-
# 6번 부속 행정동 경계 (최해성 담당): geojson의 속성 칸만 CSV로 꺼냄 (모양은 빼고)
# 실행: 저장소 맨 위 폴더(C:\github Work\#shop)에서  python 파이썬\6부속_행정동경계_CSV.py
import json, csv, os
from 공통_지도 import BOUNDARY, OUT_DIR

os.makedirs(OUT_DIR, exist_ok=True)
out = os.path.join(OUT_DIR, "6부속_행정동경계_속성.csv")
g = json.load(open(BOUNDARY, encoding="utf-8"))
cols = ["adm_cd2", "adm_cd", "adm_nm", "sgg", "sggnm", "sido", "sidonm"]
with open(out, "w", encoding="utf-8-sig", newline="") as f:
    w = csv.writer(f)
    w.writerow(cols)
    for ft in g["features"]:
        w.writerow([ft["properties"].get(c, "") for c in cols])
print("저장:", out, "행 수", len(g["features"]))
