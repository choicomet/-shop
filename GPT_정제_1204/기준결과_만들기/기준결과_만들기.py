# -*- coding: utf-8 -*-
# 기준결과(정답 CSV)를 원본에서 다시 만드는 스크립트 (Claude 작성, 2026-12-04)
# - 정제작업파일_1202/ 의 OpenRefine 작업 파일(.json) 단계와 파이썬/ 스크립트를 그대로 옮긴 것
# - 범위: --범위 전국 (기본) 또는 --범위 서울경기 (12/02 기준결과와 똑같이 나오는지 확인용)
# 실행: 저장소 맨 위 폴더에서
#   python GPT_정제_1204/기준결과_만들기/기준결과_만들기.py --범위 전국 --출력 GPT_정제_1204/기준결과_전국
# 필요한 것: pip install pandas shapely pyproj pyshp
# 원본 위치는 아래 RAW 에 적힌 저장소 안 경로(data/raw, shop-data/raw). 다른 곳에 풀었으면 그 줄만 고치세요.
# 전화번호 칸은 읽지 않아요(9·10번은 USE 칸만). 원본 파일은 읽기만 해요.
import argparse, glob, io, json, os, re, tempfile, zipfile, warnings
from decimal import Decimal
warnings.filterwarnings("ignore", category=DeprecationWarning)
import pandas as pd

RAW = {
    "경계": "shop-data/raw/boundary/HangJeongDong_ver20260701.geojson",
    "상가zip": "shop-data/raw/sbiz/소상공인시장진흥공단_상가(상권)정보_20260630.zip",   # 또는 main 압축을 푼 폴더 "소상공인시장진흥공단_상가(상권)정보_20260630"
    "상권shp": "data/raw/rone_trade_area_shp.zip",
    "인구": "data/raw/demand_api/first_run/population/202609/population_raw.csv",
    "사업체": "data/raw/demand_api/first_run/sgis/2024/sgis_company_raw.csv",
    "역": "data/raw/demand_api/first_run/stations/seoul_stations_raw.csv",
    "9번": "03_휴게음식점_인허가/식품_휴게음식점.csv",          # GitHub main 압축(shop_데이터셋_날짜통합ver)을 푼 위치
    "10번": "04_일반음식점_인허가/일반음식점_인허가_폐업포함.csv",
    "11번": "shop-data/raw/seoul/서울시 상권분석서비스(점포-행정동)_20261006.csv",
    "14번": "shop-data/raw/seoul/서울시 상권분석서비스(추정매출-행정동)_20260930.csv",
    "15번": "shop-data/raw/seoul/서울시 상권분석서비스(길단위인구-행정동)_20260930.csv",
    "17번": "경기_카드매출/카드매출_행정동_집계.csv",
    "8번": "shop-data/raw/sbiz/소상공인시장진흥공단_상가(상권)정보 업종코드_20230228.csv",   # main 압축의 02_상권업종코드/상권업종코드.csv(UTF-8)도 같은 내용
    "rone": "data/raw/rone_{t}{s}_raw.csv",                      # t = rent/floor/vacancy/convrate, s = "" / _mid / _coll
    # 소규모(s="")는 릴리스 raw_01-04_rone, 중대형·집합(_mid·_coll)은 이 브랜치 data/raw_추가_1201/rone_중대형_집합_raw.zip 을 data/raw/ 에 풀어서
}
OP = "정제작업파일_1202"          # 작업 파일 폴더 (R-ONE 표 번호를 여기서 읽음)
BASE_DAY = "2026-11-25"           # 9·10번 "최근 1년 허가" 기준일 (정할 것 7)
SG = ("11", "41")                 # 서울·경기 (행안부 시도 코드)

# R-ONE 시도 이름 → 2026-07 경계의 시도 코드.
# 광주·전남은 2026-07 경계에서 '전남광주통합특별시(12)' 하나로 합쳐졌지만 R-ONE은 2026Q2까지 둘을 따로 내므로,
# 둘을 한 주소에 넣으면 같은 분기 관측값키가 겹쳐요 → 옛 코드(광주 29, 전남 46)를 그대로 써요(옛 동 규칙과 같음).
SIDO = {"서울": "11", "부산": "26", "대구": "27", "인천": "28", "광주": "29", "대전": "30", "울산": "31",
        "세종": "36", "경기": "41", "충북": "43", "충남": "44", "전남": "46", "경북": "47", "경남": "48",
        "제주": "50", "강원": "51", "전북": "52"}

# 옛 동 대응표 (12/04). 원본 데이터에 남아 있는 2026-07 경계 밖 동 코드와, 그 동이 바뀐 2026 동.
# 근거 = 행안부 주민등록 인구 월별 자료(릴리스 raw_12_population, population/YYYYMM/population_raw.csv):
#   옛 코드가 사라진 달에 같은 시군구에서 새로 생긴 코드와 인구 합이 거의 같음을 확인함.
# 관계: 이름만 바뀜(구역 같음) → 값을 새 동 코드로 바꿔 적음 / 나뉨·합쳐짐 → 값은 옛 동 노드에 그대로 두고 dcterms:isReplacedBy 새 동
# 칸: 옛동코드8, 통계청코드(13번 2024 자료의 adm_cd, 없으면 ""), 옛동이름, 시군구, 관계, 새동코드8(| 로 여러 개), 바뀐시점, 근거
OLD_DONG = [
    ("11230536", "11060810", "용신동", "서울 동대문구", "나뉨", "11230515|11230533", "2025-07", "인구 2025-06 용신동 38,829 → 2025-07 신설동 16,405 + 용두동 22,425"),
    ("11680740", "", "일원2동", "서울 강남구", "이름만 바뀜", "11680675", "2022-12", "인구 2022-11 일원2동 17,358 → 2022-12 개포3동 17,318"),
    ("11740520", "", "상일동", "서울 강동구", "나뉨", "11740525|11740526", "2022-02 전", "인구 자료 첫 달(2022-02)에 상일동 없고 상일제1동 38,680·상일제2동 10,185만 있음"),
    ("41171580", "31041580", "안양8동", "경기 안양시 만안구", "이름만 바뀜", "41171582", "2026-07", "인구 2026-06 안양8동 7,804 → 2026-07 명학동 7,788"),
    ("41171581", "31041590", "안양9동", "경기 안양시 만안구", "이름만 바뀜", "41171583", "2026-07", "인구 2026-06 안양9동 15,493 → 2026-07 병목안동 15,478"),
    ("41171621", "31041630", "박달1동", "경기 안양시 만안구", "이름만 바뀜", "41171640", "2025-07", "인구 2025-06 박달1동 13,543 → 2025-07 박달동 13,503"),
    ("41171630", "31041640", "박달2동", "경기 안양시 만안구", "이름만 바뀜", "41171650", "2025-07", "인구 2025-06 박달2동 20,236 → 2025-07 호현동 20,186"),
    ("41461360", "31191360", "양지면", "경기 용인시 처인구", "이름만 바뀜", "41461262", "2026-01", "인구 2025-12 양지면 21,455 → 2026-01 양지읍 21,387 (면 → 읍)"),
    ("41461530", "31191530", "유림동", "경기 용인시 처인구", "나뉨", "41461535|41461536", "2025-07", "인구 2025-06 유림동 51,531 → 2025-07 유림1동 13,230 + 유림2동 38,342"),
    ("28110628", "23010640", "운서동", "인천 중구(2026-07 영종구)", "나뉨", "28155540|28155550", "2026-01", "인구 2025-12 운서동 39,685 → 2026-01 운서1동 17,451 + 운서2동 22,383 (2026-07 영종구로 코드 바뀜)"),
    ("28260740", "23080880", "아라동", "인천 서구(2026-07 검단구)", "나뉨", "28290570|28290580", "2025-10", "인구 2025-09 아라동 73,728 → 2025-10 아라1동 45,259 + 아라2동 30,745 (2026-07 검단구로 코드 바뀜)"),
    ("43770340", "33570340", "대소면", "충북 음성군", "이름만 바뀜", "43770256", "2026-03", "인구 2026-02 대소면 20,924 → 2026-03 대소읍 21,152 (면 → 읍)"),
    ("47130515", "37020510", "중부동", "경북 경주시", "합쳐짐", "47130530", "2025-09", "인구 2025-08 중부동 4,364 없어지고 황오동 5,502 → 9,835"),
]


def old_dong_table(out, bnd):
    rows = []
    names = dict(zip(bnd["동코드8"], bnd["동이름"]))
    for o, sg, nm, sgg, rel, new, when, why in OLD_DONG:
        for n in new.split("|"):
            assert n in names, f"새 동 {n} 이 2026 경계에 없음"
            rows.append([o, sg, nm, sgg, rel, n, names[n], when, why, "dong/" + o, "dong/" + n])
    t = pd.DataFrame(rows, columns=["옛동코드8", "통계청코드", "옛동이름", "시군구", "관계", "새동코드8", "새동이름", "바뀐시점", "근거", "옛동주소", "새동주소"])
    print("옛동 대응표", len(t), "줄", t["관계"].value_counts().to_dict())
    save(t, "옛동_대응표", out)
    return t


def old_dong_fix(code8):
    """옛 동 코드 → (동주소, 비고). 2026 경계에 있는 코드는 쓰지 않음."""
    for o, sg, nm, sgg, rel, new, when, why in OLD_DONG:
        if o == code8:
            if rel == "이름만 바뀜":
                return "dong/" + new, f"동 이름 바뀜: {nm} → 새 코드 {new}로 연결"
            return "dong/" + o, f"옛 동({rel}): 값은 옛 동에 둠, 옛동_대응표 참고"
    return "dong/" + code8, "2026 경계에 없음"


def save(df, name, out):
    p = os.path.join(out, name + "_정제결과.csv")
    df.to_csv(p, index=False, encoding="utf-8-sig")
    print(f"  저장 {p}  {len(df):,}행")


# ---------- 공통: 행정동 경계 ----------
def load_boundary(scope):
    from shapely.geometry import shape
    g = json.load(open(RAW["경계"], encoding="utf-8"))
    feats = [f for f in g["features"] if scope == "전국" or f["properties"]["sido"] in SG]
    codes = [f["properties"]["adm_cd2"][:8] for f in feats]
    geoms = [shape(f["geometry"]) for f in feats]
    return g, feats, codes, geoms


class DongFinder:
    def __init__(self, codes, geoms):
        from shapely.strtree import STRtree
        self.codes, self.tree = codes, STRtree(geoms)

    def find_many(self, xs, ys):
        from shapely.geometry import Point
        out, pts, idx = [""] * len(xs), [], []
        for i, (x, y) in enumerate(zip(xs, ys)):
            try:
                x, y = float(x), float(y)
            except (TypeError, ValueError):
                continue
            if x != x or y != y:
                continue
            pts.append(Point(x, y)); idx.append(i)
        if pts:
            p, g = self.tree.query(pts, predicate="within")
            for a, b in zip(p, g):
                out[idx[a]] = self.codes[b]
        return out


def zip_name(info):
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("cp949")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return info.filename


def read_sbiz(cols, scope):
    """7번 상가정보: 전국이면 시도 파일 모두, 서울경기면 _서울_·_경기_ 파일만.
    RAW["상가zip"]이 zip(릴리스)이든, 압축을 푼 폴더(main 압축 안 '소상공인시장진흥공단_상가(상권)정보_20260630/')이든 됨"""
    src = RAW["상가zip"]; parts = []
    if os.path.isdir(src):
        items = [(os.path.basename(f), f) for f in sorted(glob.glob(os.path.join(src, "*.csv")))]
        opener = lambda x: x
    else:
        z = zipfile.ZipFile(src)
        items = [(zip_name(i), i) for i in z.infolist()]
        opener = z.open
    for n, h in items:
        if not n.endswith(".csv"):
            continue
        if scope != "전국" and not ("_서울_" in n or "_경기_" in n):
            continue
        parts.append(pd.read_csv(opener(h), usecols=cols, dtype=str, keep_default_na=False))
    return pd.concat(parts, ignore_index=True)


def fix_store_dong(st, finder, valid):
    st["동코드8"] = st["행정동코드"].str[:8]
    bad = ~st["동코드8"].isin(valid)
    if bad.any():
        st.loc[bad, "동코드8"] = finder.find_many(st.loc[bad, "경도"].tolist(), st.loc[bad, "위도"].tolist())
    return int(bad.sum())


# ---------- 1~4번, 중대형·집합 ----------
def rone(scope, out):
    T = {"임대료": "rent", "층별임대료": "floor", "공실률": "vacancy", "전환율": "convrate"}
    jobs = [("1번_소규모_임대료", "rent", ""), ("2번_소규모_층별임대료", "floor", ""),
            ("3번_소규모_공실률", "vacancy", ""), ("4번_소규모_전환율", "convrate", "")]
    for k, t in T.items():
        jobs += [("중대형_" + k, t, "_mid"), ("집합_" + k, t, "_coll")]
    for name, t, s in jobs:
        ops = json.load(open(os.path.join(OP, name + ".json"), encoding="utf-8"))
        statbl = [re.match(r"STATBL_ID = (\S+) 이 아닌", o["description"]).group(1)
                  for o in ops if o["op"] == "core/row-removal" and o["description"].startswith("STATBL_ID")][0]
        drop = [o["columnName"] for o in ops if o["op"] == "core/column-removal"]
        typ = {"": "소규모", "_mid": "중대형", "_coll": "집합"}[s]
        eng = {"": "small", "_mid": "mid", "_coll": "coll"}[s]
        d = pd.read_csv(RAW["rone"].format(t=t, s=s), dtype=str, keep_default_na=False)
        d = d.drop(columns=[c for c in ("상가유형", "통계종류") if c in d.columns])
        d = d[d.STATBL_ID == statbl]
        col = "GRP_FULLNM" if t == "floor" else "CLS_FULLNM"
        if scope != "전국":
            d = d[d[col].str.match(r"^(서울|경기)")]
        if t == "floor":
            d = d[d.ITM_NM != "효용비율"]
        d = d.drop(columns=drop)
        names = set(d[col])
        parents = {">".join(x.split(">")[:2]) for x in names if len(x.split(">")) == 3}

        def level(x):
            if ">" not in x:
                return "전국" if x == "전국" else "시도평균"
            return "권역" if (len(x.split(">")) == 2 and x in parents) else "상권"

        def target(x, lv):
            if lv == "전국":
                return "nation/KR"
            if lv == "시도평균":
                return "sido/" + SIDO[x]
            if lv == "권역":
                return "region/" + x.replace(">", "-")
            return "area/" + x.split(">")[-1].replace("/", "-").replace(" ", "_")

        d["수준"] = [level(x) for x in d[col]]
        d["분기"] = d.WRTTIME_IDTFR_ID.str[0:4] + "Q" + d.WRTTIME_IDTFR_ID.str[5:6]
        d["대상주소"] = [target(x, lv) for x, lv in zip(d[col], d["수준"])]
        d["상가유형"] = typ
        if t == "floor":
            d["값상태"] = ["빈칸" if x.strip() == "" else ("0" if float(x) == 0 else "정상") for x in d.DTA_VAL]
            d["관측값키"] = [f"obs/{t}-{eng}/" + a.replace("/", "-") + "_" + c + "_" + q
                          for a, c, q in zip(d["대상주소"], d["CLS_NM"], d["분기"])]
        else:
            d["관측값키"] = [f"obs/{t}-{eng}/" + a.replace("/", "-") + "_" + q for a, q in zip(d["대상주소"], d["분기"])]
        print(name, d["수준"].value_counts().to_dict())
        save(d, name, out)


# ---------- 6번 부속 ----------
def boundary_table(scope, out):
    g, feats, _, _ = load_boundary(scope)
    cols = ["adm_cd2", "adm_cd", "adm_nm", "sgg", "sggnm", "sido", "sidonm"]
    a = pd.DataFrame([[f["properties"].get(c, "") for c in cols] for f in feats], columns=cols).astype(str)
    a["동코드8"] = a.adm_cd2.str[0:8]
    a["동주소"] = "dong/" + a["동코드8"]
    a["시군구주소"] = "sgg/" + a.sgg
    a["시도주소"] = "sido/" + a.sido
    a["동이름"] = a.adm_nm.map(lambda v: v.split(" ")[-1])
    a["시동이름"] = a.adm_nm.map(lambda v: re.sub(r"^(.+?시).+구$", r"\1", v.split(" ")[1]) + " " + v.split(" ")[-1])
    print("6부속", a.sido.value_counts().sort_index().to_dict())
    save(a, "6부속_행정동경계", out)
    return a


# ---------- 6번 상권-동 연결 ----------
def area_link(scope, out, finder, codes, geoms, st):
    import shapefile
    from shapely.geometry import shape, Point
    from shapely.ops import transform, unary_union
    from shapely.strtree import STRtree
    from pyproj import Transformer
    region = unary_union(geoms)
    tmp = tempfile.mkdtemp(); zipfile.ZipFile(RAW["상권shp"]).extractall(tmp)
    r = shapefile.Reader(glob.glob(os.path.join(tmp, "*.shp"))[0], encoding="utf-8")
    names = [f[0] for f in r.fields[1:]]
    tr = Transformer.from_crs(3857, 4326, always_xy=True).transform
    polys = {}
    for sr, rec in zip(r.shapes(), r.records()):
        p = transform(tr, shape(sr.__geo_interface__))
        if p.intersects(region):
            polys.setdefault(rec[names.index("sec_nm")], []).append(p)
    polys = {k: unary_union(v) for k, v in polys.items()}
    area_names = list(polys); tree = STRtree([polys[k] for k in area_names])
    P = [Point(float(x), float(y)) for x, y in zip(st["경도"], st["위도"])]
    pi, gi = tree.query(P, predicate="within")
    link = pd.DataFrame({"동코드8": st["동코드8"].values[pi], "상권": [area_names[j] for j in gi]})
    link = link[link["동코드8"] != ""].groupby(["동코드8", "상권"]).size().reset_index(name="점포수")
    link["점포수"] = link["점포수"].astype(str)
    enc = lambda v: v.replace("/", "-").replace(" ", "_")
    link["상권주소"] = "area/" + link["상권"].map(enc)
    link["동주소"] = "dong/" + link["동코드8"]
    link["연결주소"] = "link/" + link["동코드8"] + "_" + link["상권"].map(enc)
    print("6번 상권", len(polys), "/ 연결 상권", link["상권"].nunique(), "/ 동", link["동코드8"].nunique())
    save(link, "6번_상권동연결", out)


# ---------- 7번 ----------
def store_count(out, st):
    s = st[st["동코드8"] != ""]
    agg = s.groupby(["동코드8", "상권업종소분류코드"]).size().reset_index(name="점포수")
    agg.columns = ["행정동코드", "소분류코드", "점포수"]
    agg["점포수"] = agg["점포수"].astype(str)
    agg["동주소"] = "dong/" + agg["행정동코드"]
    agg["업종주소"] = "induty/" + agg["소분류코드"]
    agg["관측값키"] = "obs/store/" + agg["행정동코드"] + "_" + agg["소분류코드"]
    print("7번 점포 합", agg["점포수"].astype(int).sum(), "/ 동찾기 실패", int((st["동코드8"] == "").sum()))
    save(agg, "7번_상가정보_동업종점포수", out)


# ---------- 9·10번 ----------
def licence(scope, out, finder, sb):
    from pyproj import Transformer
    USE = ["관리번호", "업태구분명", "영업상태명", "인허가일자", "지번주소", "도로명주소"]
    tr = Transformer.from_crs(5174, 4326, always_xy=True)

    def lot_key(a):
        m = re.match(r"^(\S+\s+\S+(?:\s+\S+구)?\s+\S+?[동가리로]\d*가?\s+(?:산\s*)?\d+(?:-\d+)?)", str(a).strip())
        return m.group(1).replace(" ", "") if m else ""
    # 좌표 없는 가게용: 7번 점포의 지번주소(번지까지) → 동. 점포 동은 2026 경계로 고친 동코드8을 씀
    # (전국에서는 7번 원본 행정동코드에 2026 개편 전 코드가 섞여 있어서. 서울·경기 결과는 원래 스크립트와 같음)
    sb = sb[sb["행정동코드"] != ""].copy(); sb["k"] = sb["지번주소"].map(lot_key); sb = sb[sb["k"] != ""]
    lot2dong = sb.groupby("k")["행정동코드"].agg(lambda s: s.str[:8].mode().iat[0]).to_dict()
    for no, pre, name in ((9, "licrest", "9번_휴게음식점_동업태수"), (10, "licfood", "10번_일반음식점_동업태수")):
        src = RAW[f"{no}번"]; enc = "utf-8-sig"
        try:
            open(src, encoding=enc).readline()
        except UnicodeDecodeError:
            enc = "cp949"
        pick = lambda c: c in USE or c.startswith("좌표정보")
        d = pd.read_csv(src, encoding=enc, usecols=pick, dtype=str, keep_default_na=False)
        xc = [c for c in d.columns if c.startswith("좌표정보") and "X" in c.upper()][0]
        yc = [c for c in d.columns if c.startswith("좌표정보") and "Y" in c.upper()][0]
        if scope != "전국":
            addr = d["지번주소"].where(d["지번주소"] != "", d["도로명주소"])
            d = d[addr.str.match(r"^(서울특별시|경기도)")].copy()
        n0 = len(d)
        d = d[~d.duplicated("관리번호")].copy()
        x = pd.to_numeric(d[xc], errors="coerce"); y = pd.to_numeric(d[yc], errors="coerce")
        ok = x.notna() & y.notna() & (x > 0) & (y > 0)
        lon, lat = tr.transform(x[ok].values, y[ok].values)
        d["동코드8"] = ""
        d.loc[ok, "동코드8"] = finder.find_many(list(lon), list(lat))
        miss = d["동코드8"] == ""
        d.loc[miss, "동코드8"] = d.loc[miss, "지번주소"].map(lambda a: lot2dong.get(lot_key(a), ""))
        fail = d["동코드8"] == ""
        open_ = d["영업상태명"] == "영업/정상"
        lo = str(pd.Timestamp(BASE_DAY) - pd.DateOffset(years=1))[:10]
        new = (d["인허가일자"].str[:10] > lo) & (d["인허가일자"].str[:10] <= BASE_DAY)
        g = d[~fail]
        a = g[open_[~fail]].groupby(["동코드8", "업태구분명"]).size().rename("영업중수")
        b = g[new[~fail]].groupby(["동코드8", "업태구분명"]).size().rename("최근1년허가수")
        agg = pd.concat([a, b], axis=1).fillna(0).astype(int).reset_index()
        agg = agg.astype(str)
        enc_ = lambda v: v.replace("/", "-").replace(" ", "_")
        blank = agg["업태구분명"].str.strip() == ""
        agg["동주소"] = "dong/" + agg["동코드8"]
        agg["업태주소"] = ["" if b_ else "licbiz/" + enc_(v) for v, b_ in zip(agg["업태구분명"], blank)]
        agg["관측값키"] = ["" if b_ else f"obs/{pre}/" + c + "_" + enc_(v) for c, v, b_ in zip(agg["동코드8"], agg["업태구분명"], blank)]
        agg["관측값키_최근1년"] = ["" if b_ else f"obs/{pre}-new/" + c + "_" + enc_(v) for c, v, b_ in zip(agg["동코드8"], agg["업태구분명"], blank)]
        agg["비고"] = ["업태 빈칸" if b_ else "" for b_ in blank]
        print(f"{no}번 범위 안 {n0:,}행 / 영업 중 {int(open_.sum()):,} (동찾기 실패 {int((open_ & fail).sum())})")
        save(agg, name, out)


# ---------- 12번 ----------
def population(scope, out, bnd):
    p = pd.read_csv(RAW["인구"], dtype=str, keep_default_na=False)
    if scope != "전국":
        p = p[p["행정기관코드"].str.match(r"^(11|41)")]
    p = p[["행정기관코드", "기준연월", "계"]].copy()
    p["동코드8"] = p["행정기관코드"].str[0:8]
    p["동주소"] = "dong/" + p["동코드8"]
    p["비고"] = ["" if c in set(bnd["동코드8"]) else "2026 경계에 없음" for c in p["동코드8"]]
    print("12번 비고", p["비고"].value_counts().to_dict())
    save(p, "12번_주민인구", out)


# ---------- 13번 ----------
def company(scope, out, bnd):
    """통계청 코드(adm_cd) → 행안부 동코드8.
    1) 6부속 표의 adm_cd(통계청)와 같으면 그 동.
    2) 안 맞으면(2026 개편으로 코드가 바뀐 동) '코드로 짝이 안 된 2026 동' 가운데 동 이름이 같은 동이 하나뿐이면 그 동.
    3) 이름이 같은 동이 여럿이면, 같은 옛 시군구(adm_cd 앞 5자리)에서 2)로 짝지어진 동들의 2026 시군구 안에서 하나뿐이면 그 동.
    4) 그래도 못 찾으면 옛동 대응표(OLD_DONG): 이름만 바뀐 동 → 새 동 코드, 나뉘거나 합쳐진 동 → 옛 동 코드(옛 동 노드에 값).
    5) 대응표에도 없으면 빈칸 + 비고 '2026 경계에 없음' (KG에서 빠짐). 값은 바꾸지 않고 코드만 바꿔 적음(추정 아님)."""
    s = pd.read_csv(RAW["사업체"], dtype=str, keep_default_na=False)
    if scope != "전국":
        s = s[s.adm_cd.str.match(r"^(11|31)")]
    s = s.drop(columns=["all_corp_cnt", "all_worker_cnt", "corp_cnt"]).copy()
    by_code = dict(zip(bnd.adm_cd, bnd["동코드8"]))
    code_hit = s.adm_cd.isin(by_code)
    free = bnd[~bnd.adm_cd.isin(set(s.adm_cd))]            # 코드로 짝이 안 된 2026 동
    name_of = s.adm_nm.str.strip()
    res = {i: by_code[c] for i, c in zip(s.index[code_hit], s.adm_cd[code_hit])}
    learned = {}
    for i in s.index[~code_hit]:
        cand = free[free["동이름"] == name_of[i]]
        if len(cand) == 1:
            res[i] = cand["동코드8"].iat[0]
            learned.setdefault(s.adm_cd[i][:5], set()).add(cand.sgg.iat[0])
    for i in s.index[~code_hit]:
        if i in res:
            continue
        cand = free[(free["동이름"] == name_of[i]) & free.sgg.isin(learned.get(s.adm_cd[i][:5], set()))]
        if len(cand) == 1:
            res[i] = cand["동코드8"].iat[0]
    note = {i: ("" if code_hit[i] else "코드 바뀜: 이름으로 연결") for i in res}
    # 4) 그래도 못 찾은 동은 옛동 대응표(OLD_DONG)로: 이름만 바뀜 → 새 동 코드, 나뉨·합쳐짐 → 옛 동 코드(옛 동 노드)
    by_sgis = {sg: (o, nm, rel, new) for o, sg, nm, sgg, rel, new, when, why in OLD_DONG if sg}
    for i in s.index:
        if i in res or s.adm_cd[i] not in by_sgis:
            continue
        o, nm, rel, new = by_sgis[s.adm_cd[i]]
        if rel == "이름만 바뀜":
            res[i], note[i] = new, f"동 이름 바뀜: {nm} → 새 코드 {new}로 연결"
        else:
            res[i], note[i] = o, f"옛 동({rel}): 값은 옛 동에 둠, 옛동_대응표 참고"
    s["동코드8"] = [res.get(i, "") for i in s.index]
    s["동주소"] = ["dong/" + c if c else "" for c in s["동코드8"]]
    s["비고"] = [note.get(i, "2026 경계에 없음") for i in s.index]
    s = s.drop(columns=["adm_nm"])
    dup = s[s["동코드8"] != ""]["동코드8"].duplicated().sum()
    print("13번 비고", s["비고"].value_counts().to_dict(), "/ 동코드8 겹침", int(dup))
    save(s, "13번_사업체종사자", out)


# ---------- 16번 ----------
def stations(out, finder, codes, geoms):
    from shapely.geometry import Point
    from shapely.ops import transform
    from shapely.strtree import STRtree
    from pyproj import Transformer
    st = pd.read_csv(RAW["역"], dtype=str, keep_default_na=False)
    st["동코드8"] = finder.find_many(st["LOT"].tolist(), st["LAT"].tolist())
    inside = st[st["동코드8"] != ""].copy()
    tm = Transformer.from_crs(4326, 5179, always_xy=True).transform
    tree = STRtree([transform(tm, g) for g in geoms]); rows = []
    for _, r in inside.iterrows():
        c = transform(tm, Point(float(r["LOT"]), float(r["LAT"]))).buffer(500)
        for j in tree.query(c, predicate="intersects"):
            rows.append((codes[j], r["BLDN_ID"]))
    near = pd.DataFrame(rows, columns=["동코드8", "BLDN_ID"]).drop_duplicates()
    a = inside[["BLDN_ID", "BLDN_NM", "동코드8"]].copy()
    a["역주소"] = "station/" + a.BLDN_ID; a["동주소"] = "dong/" + a["동코드8"]
    near["동주소"] = "dong/" + near["동코드8"]; near["역주소"] = "station/" + near.BLDN_ID
    print("16번 역", len(st), "/ 경계 안", len(inside), "/ 역세권 줄", len(near))
    save(a, "16번_역_동", out); save(near, "16번_동_역세권", out)


# ---------- 8번 ----------
def induty(out):
    enc = "cp949"
    try:
        d = pd.read_csv(RAW["8번"], dtype=str, keep_default_na=False, encoding=enc)
    except UnicodeDecodeError:
        d = pd.read_csv(RAW["8번"], dtype=str, keep_default_na=False, encoding="utf-8-sig")
    for a in ("대", "중", "소"):
        d[a + "분류주소"] = "induty/" + d[a + "분류코드"]
    save(d, "8번_업종코드", out)


# ---------- 11·14·15번 (서울 상권분석, 2026Q2) ----------
def seoul(out, bnd):
    valid = set(bnd["동코드8"])
    jobs = [("11번", "11번_서울점포", "svcstore", ["행정동_코드_명", "일반_점포_수", "개업_율", "폐업_률"], None),
            ("14번", "14번_서울매출", "sales", None, ["기준_년분기_코드", "행정동_코드", "서비스_업종_코드", "서비스_업종_코드_명", "당월_매출_금액", "당월_매출_건수"]),
            ("15번", "15번_서울유동인구", "foot", None, ["기준_년분기_코드", "행정동_코드", "총_유동인구_수", "시간대_00_06_유동인구_수", "시간대_06_11_유동인구_수",
                                                  "시간대_11_14_유동인구_수", "시간대_14_17_유동인구_수", "시간대_17_21_유동인구_수", "시간대_21_24_유동인구_수"])]
    for key, name, pre, drop, keep in jobs:
        d = pd.read_csv(RAW[key], dtype=str, keep_default_na=False, encoding="cp949")
        d = d[d["기준_년분기_코드"] == "20262"]
        d = d.drop(columns=drop) if drop else d[keep]
        d = d.copy()
        d["분기"] = d["기준_년분기_코드"].str[0:4] + "Q" + d["기준_년분기_코드"].str[4:5]
        fix = {c: (("dong/" + c, "") if c in valid else old_dong_fix(c)) for c in set(d["행정동_코드"])}
        d["동주소"] = d["행정동_코드"].map(lambda c: fix[c][0])
        if pre != "foot":
            d["업종주소"] = "svc/" + d["서비스_업종_코드"]
            d["관측값키"] = f"obs/{pre}/" + d["행정동_코드"] + "_" + d["서비스_업종_코드"] + "_" + d["분기"]
        else:
            d["관측값키"] = f"obs/{pre}/" + d["행정동_코드"] + "_" + d["분기"]
        d["비고"] = d["행정동_코드"].map(lambda c: fix[c][1])
        print(name, d["비고"].value_counts().to_dict())
        save(d, name, out)


# ---------- 17번 (경기 카드매출, 2026년 4~6월 합) ----------
def card(out, bnd):
    valid = set(bnd["동코드8"])
    d = pd.read_csv(RAW["17번"], encoding="cp949", dtype=str, keep_default_na=False)
    d = d[d["기준년월"].isin(["202604", "202605", "202606"]) & (d["중분류업종코드"] != "TO")].copy()
    d["동코드8"] = d["행정동코드"].str[:8]
    d["금액"] = d["매출금액"].map(Decimal)
    agg = d.groupby(["동코드8", "중분류업종코드"])["금액"].sum().reset_index()
    agg["금액"] = agg["금액"].map(lambda v: format(v.normalize(), "f"))
    agg.columns = ["동코드8", "업종코드", "매출금액"]
    fix = {c: (("dong/" + c, "") if c in valid else old_dong_fix(c)) for c in set(agg["동코드8"])}
    agg["동주소"] = agg["동코드8"].map(lambda c: fix[c][0])
    agg["업종주소"] = "card/" + agg["업종코드"]
    agg["관측값키"] = "obs/card/" + agg["동코드8"] + "_" + agg["업종코드"] + "_2026Q2"
    agg["비고"] = agg["동코드8"].map(lambda c: fix[c][1])
    print("17번", agg["비고"].value_counts().to_dict())
    save(agg, "17번_경기카드매출", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--범위", default="전국", choices=["전국", "서울경기"])
    ap.add_argument("--출력", default="GPT_정제_1204/기준결과_전국")
    ap.add_argument("--할것", default="rone,6부속,6,7,8,9_10,11_14_15,12,13,16,17,옛동")
    a = ap.parse_args(); os.makedirs(a.출력, exist_ok=True); todo = a.할것.split(",")
    print("범위:", a.범위)
    if "rone" in todo:
        rone(a.범위, a.출력)
    bnd = boundary_table(a.범위, a.출력)
    if "옛동" in todo:
        old_dong_table(a.출력, boundary_table("전국", tempfile.mkdtemp()) if a.범위 != "전국" else bnd)
    if "8" in todo:
        induty(a.출력)
    if "11_14_15" in todo:
        seoul(a.출력, bnd)
    if "17" in todo:
        card(a.출력, bnd)
    if {"6", "7", "9_10", "16"} & set(todo):
        _, _, codes, geoms = load_boundary(a.범위)
        finder = DongFinder(codes, geoms)
        if {"6", "7", "9_10"} & set(todo):
            st = read_sbiz(["상가업소번호", "상권업종소분류코드", "행정동코드", "경도", "위도", "지번주소"], a.범위)
            nfix = fix_store_dong(st, finder, set(codes))
            print("7번 점포", len(st), "/ 좌표로 동을 다시 찾은 점포", nfix)
            if "7" in todo:
                store_count(a.출력, st)
            if "6" in todo:
                area_link(a.범위, a.출력, finder, codes, geoms, st)
            if "9_10" in todo:
                licence(a.범위, a.출력, finder, st[["지번주소", "동코드8"]].rename(columns={"동코드8": "행정동코드"}))
            del st
        if "16" in todo:
            stations(a.출력, finder, codes, geoms)
    if "12" in todo:
        population(a.범위, a.출력, bnd)
    if "13" in todo:
        company(a.범위, a.출력, bnd)
