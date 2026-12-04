# -*- coding: utf-8 -*-
# 17번 경기 카드매출 (백승환 담당): 2026년 4~6월을 합쳐 2026Q2 값을 만듦 (TO 합계 줄은 뺌)
# 결과 칸: 동코드8, 업종코드, 매출금액
# 실행: 저장소 맨 위 폴더에서  python 파이썬\17번_카드매출_분기합.py
# SRC는 GitHub main 압축(shop_데이터셋_날짜통합ver)을 푼 위치에 맞게 바꾸세요.
import os
from decimal import Decimal
import pandas as pd
from 공통_지도 import OUT_DIR

SRC = "경기_카드매출/카드매출_행정동_집계.csv"
d = pd.read_csv(SRC, encoding="cp949", dtype=str, keep_default_na=False)
print("원본", len(d))
d = d[d["기준년월"].isin(["202604", "202605", "202606"]) & (d["중분류업종코드"] != "TO")].copy()
print("4~6월, TO 뺀 행", len(d))
d["동코드8"] = d["행정동코드"].str[:8]
d["금액"] = d["매출금액"].map(Decimal)           # 소수 자리 그대로 더하려고 Decimal 사용
agg = d.groupby(["동코드8", "중분류업종코드"])["금액"].sum().reset_index()
agg["금액"] = agg["금액"].map(lambda v: format(v.normalize(), "f"))
agg.columns = ["동코드8", "업종코드", "매출금액"]
os.makedirs(OUT_DIR, exist_ok=True)
out = os.path.join(OUT_DIR, "17번_카드매출_2026Q2.csv")
agg.to_csv(out, index=False, encoding="utf-8-sig")
print("저장:", out, "행", len(agg), "/ 동", agg["동코드8"].nunique(), "/ 업종", agg["업종코드"].nunique())
