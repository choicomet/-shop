# -*- coding: utf-8 -*-
# 7번 상가정보 (백승환 담당): 서울·경기 점포를 (행정동코드, 소분류코드)별로 셈
# 결과 칸: 행정동코드, 소분류코드, 점포수
# 실행: 저장소 맨 위 폴더에서  python 파이썬\7번_동_업종_점포수.py
import os
from 공통_지도 import load_dongs, DongFinder, read_sbiz, fix_store_dong, OUT_DIR

codes, geoms = load_dongs()
finder = DongFinder(codes, geoms)
st = read_sbiz(["상가업소번호", "상권업종소분류코드", "행정동코드", "경도", "위도"])
print("점포", len(st), st["원본파일"].value_counts().to_dict())
print("상가업소번호 중복", int(st["상가업소번호"].duplicated().sum()))
nfix = fix_store_dong(st, finder, set(codes))
fail = st["동코드8"] == ""
print("2026 경계에 없는 행정동코드", nfix, "→ 좌표로도 못 찾은 점포", int(fail.sum()))
st = st[~fail]
agg = st.groupby(["동코드8", "상권업종소분류코드"]).size().reset_index(name="점포수")
agg.columns = ["행정동코드", "소분류코드", "점포수"]
os.makedirs(OUT_DIR, exist_ok=True)
out = os.path.join(OUT_DIR, "7번_동_업종_점포수.csv")
agg.to_csv(out, index=False, encoding="utf-8-sig")
s = agg.groupby(agg["행정동코드"].str[:2])["점포수"].sum().to_dict()
print("저장:", out, "행", len(agg), "/ 동", agg["행정동코드"].nunique(), "/ 업종", agg["소분류코드"].nunique(), "/ 점포 합", s)
