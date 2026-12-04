# -*- coding: utf-8 -*-
# 9번 휴게음식점·10번 일반음식점 인허가 (백승환 담당): 좌표로 동을 찾아 (동, 업태)별로 셈
# 결과: 9번_동_업태수.csv, 10번_동_업태수.csv  칸: 동코드8, 업태구분명, 영업중수, 최근1년허가수
#       9번_동찾기실패.csv, 10번_동찾기실패.csv  (동을 못 찾은 영업 중 가게 수, 업태별)
# 전화번호 칸은 읽지 않음 (아래 USE에 있는 칸만 읽음)
# 실행: 저장소 맨 위 폴더에서  python 파이썬\9_10번_인허가_동찾기_집계.py
# SRC9·SRC10은 GitHub main 압축(shop_데이터셋_날짜통합ver)을 푼 위치에 맞게 바꾸세요.
import os, re
import pandas as pd
from pyproj import Transformer
from 공통_지도 import load_dongs, DongFinder, read_sbiz, OUT_DIR

SRC9 = "03_휴게음식점_인허가/식품_휴게음식점.csv"
SRC10 = "04_일반음식점_인허가/일반음식점_인허가_폐업포함.csv"
BASE_DAY = "2026-11-25"   # 기준일: 파일 받은 날. "최근 1년 허가" = 이 날짜 전 1년 안에 허가 (정할 것 7번)
USE = ["관리번호", "업태구분명", "영업상태명", "인허가일자", "지번주소", "도로명주소"]

codes, geoms = load_dongs()
finder = DongFinder(codes, geoms)
tr = Transformer.from_crs(5174, 4326, always_xy=True)   # 옛 한국 좌표계 → 위경도

# 좌표 없는 가게용: 7번 점포의 지번주소(번지까지) → 동
def lot_key(a):
    m = re.match(r"^(\S+\s+\S+(?:\s+\S+구)?\s+\S+?[동가리로]\d*가?\s+(?:산\s*)?\d+(?:-\d+)?)", str(a).strip())
    return m.group(1).replace(" ", "") if m else ""
sb = read_sbiz(["지번주소", "행정동코드"])
sb["k"] = sb["지번주소"].map(lot_key)
sb = sb[sb["k"] != ""]
lot2dong = sb.groupby("k")["행정동코드"].agg(lambda s: s.str[:8].mode().iat[0]).to_dict()
print("7번 지번주소 열쇠", len(lot2dong))

def run(no, src, prefix):
    enc = "utf-8-sig"
    try:
        open(src, encoding=enc).readline()
    except UnicodeDecodeError:
        enc = "cp949"
    pick = lambda c: c in USE or c.startswith("좌표정보")   # 전화번호 칸은 고르지 않음
    d = pd.read_csv(src, encoding=enc, usecols=pick, dtype=str, keep_default_na=False)
    xc = [c for c in d.columns if c.startswith("좌표정보") and "X" in c.upper()][0]
    yc = [c for c in d.columns if c.startswith("좌표정보") and "Y" in c.upper()][0]
    print(f"\n[{no}번] 원본 {len(d):,}행, 읽은 칸 {list(d.columns)}")
    addr = d["지번주소"].where(d["지번주소"] != "", d["도로명주소"])
    d = d[addr.str.match(r"^(서울특별시|경기도)")].copy()
    print(f"  서울·경기 {len(d):,}행")
    dup = d.duplicated("관리번호")
    print(f"  관리번호 중복 {int(dup.sum())}행 → 한 번만 셈 (정할 것 8번)")
    d = d[~dup]
    # 좌표 → 위경도 → 동
    x = pd.to_numeric(d[xc], errors="coerce"); y = pd.to_numeric(d[yc], errors="coerce")
    ok = x.notna() & y.notna() & (x > 0) & (y > 0)
    lon, lat = tr.transform(x[ok].values, y[ok].values)
    d["동코드8"] = ""
    d.loc[ok, "동코드8"] = finder.find_many(list(lon), list(lat))
    nocoord = int((~ok).sum())
    miss = d["동코드8"] == ""
    d.loc[miss, "동코드8"] = d.loc[miss, "지번주소"].map(lambda a: lot2dong.get(lot_key(a), ""))
    fail = d["동코드8"] == ""
    print(f"  좌표 없음 {nocoord}행, 좌표로 못 찾음 {int(miss.sum()) - nocoord}행 → 지번주소로 찾음 {int(miss.sum() - fail.sum())}, 끝내 실패 {int(fail.sum())}")
    open_ = d["영업상태명"] == "영업/정상"
    new = (d["인허가일자"].str[:10] > str(pd.Timestamp(BASE_DAY) - pd.DateOffset(years=1))[:10]) & (d["인허가일자"].str[:10] <= BASE_DAY)
    print(f"  영업 중 {int(open_.sum()):,} (그중 동 찾기 실패 {int((open_ & fail).sum())}), 최근 1년 허가 {int(new.sum()):,}")
    g = d[~fail]
    a = g[open_[~fail]].groupby(["동코드8", "업태구분명"]).size().rename("영업중수")
    b = g[new[~fail]].groupby(["동코드8", "업태구분명"]).size().rename("최근1년허가수")
    agg = pd.concat([a, b], axis=1).fillna(0).astype(int).reset_index()
    out = os.path.join(OUT_DIR, f"{no}번_동_업태수.csv")
    agg.to_csv(out, index=False, encoding="utf-8-sig")
    f = d[fail & open_].groupby("업태구분명").size().rename("동찾기실패_영업중수").reset_index()
    f.to_csv(os.path.join(OUT_DIR, f"{no}번_동찾기실패.csv"), index=False, encoding="utf-8-sig")
    print(f"  저장: {out} 행 {len(agg):,} / 동 {agg['동코드8'].nunique()} / 업태 {agg['업태구분명'].nunique()} / 영업중수 합 {agg['영업중수'].sum():,}")
    print(f"  확인: 영업중수 합 + 동찾기 실패 = {agg['영업중수'].sum() + int((open_ & fail).sum()):,} = 서울·경기 영업 중 {int(open_.sum()):,}")

os.makedirs(OUT_DIR, exist_ok=True)
run(9, SRC9, "licrest")
run(10, SRC10, "licfood")
