# 5장 정제 Agent — 데이터셋별 '컬럼 → Skill' 지정과 처리 기준 (4-2 점검에서 찾은 문제를 여기서 처리한다)
#
# 공통 규약 (교재 5장)
#   · 정제본 헤더는 영문 snake_case, UTF-8(BOM) — 원본 컬럼명은 규칙서에 짝으로 남긴다
#   · K1 법정동코드 10자리 문자열 (행정동 8자리 · 통계청 코드 등 다른 체계는 이름을 구분해 따로 둔다)
#   · K2 WGS84 경위도 소수점 6자리 (lat, lng)
#   · K4 날짜 YYYY-MM-DD / 연월 YYYY-MM / 분기 YYYY-Qn / 연도 YYYY
#   · K5 원본 분류코드는 그대로 두고 표준 분류(우리 서비스 업종)를 옆 컬럼에 붙인다
#   · 이름은 덮어쓰지 않고 name_norm 을 새로 만든다
#   · 판단이 안 되는 값은 지우지 않고 빈 값(보류)으로 두고 건수를 센다. 행을 빼야 하면 data/review/ 에 둔다

import io
import json
import glob
import zipfile
import pathlib

import pandas as pd

from . import skills as S
from .runner import Run, ROOT, filled
from . import shp_io as shp

RAW = ROOT / "data" / "raw"
SRAW = ROOT / "shop-data" / "raw"
TEAM = RAW / "team_received" / "github_02dfa6a7"


def read(path, enc="utf-8-sig", **kw):
    return pd.read_csv(path, dtype=str, keep_default_na=False, encoding=enc, **kw)


def col(run, out, raw, src, dst, fn, *a, **kw):
    """raw[src] 에 Skill fn 을 적용해 out[dst] 에 넣고 기록한다."""
    res_series, res = fn(raw[src], *a, **kw)
    out[dst] = res_series
    run.col(src, dst, fn.__name__, res, raw[src], res_series)
    return res_series


def text(run, out, raw, pairs):
    for src, dst in pairs:
        col(run, out, raw, src, dst, S.trim_text)


# ── CS-01~04 부동산원 임대동향 ───────────────────────────────────
RONE = {
    "CS-01": (1, "rone_rent_raw.csv", "rone_rent", "CLS", "임대료"),
    "CS-02": (2, "rone_floor_raw.csv", "rone_floor", "GRP", "층별 임대료·효용비율"),
    "CS-03": (3, "rone_vacancy_raw.csv", "rone_vacancy", "CLS", "공실률"),
    "CS-04": (4, "rone_convrate_raw.csv", "rone_convrate", "CLS", "전환율"),
}
VALUE_COL = {"임대료": "rent_krw1000_per_m2", "효용비율": "floor_utility_ratio_pct",
             "공실률": "vacancy_rate_pct", "전환율": "conversion_rate_pct"}


def _level(cls_id):
    return "전국" if cls_id == "500001" else "상위지역" if cls_id.startswith("51") else "상권" if cls_id.startswith("52") else ""


def clean_rone(ds_id):
    no, fname, out_name, area, label = RONE[ds_id]
    run = Run(no, ds_id, f"부동산원 {label}", [f"data/raw/{fname}"])
    raw = read(RAW / fname)
    run.raw_rows = len(raw)
    o = pd.DataFrame(index=raw.index)
    col(run, o, raw, "WRTTIME_IDTFR_ID", "quarter", S.quarter_iso, source="YYYY0Q")
    text(run, o, raw, [(f"{area}_NM", "area_name"), (f"{area}_FULLNM", "area_fullname")])
    if area == "GRP":
        text(run, o, raw, [("CLS_NM", "floor")])
    col(run, o, raw, "ITM_NM", "item", S.label_fix, {"전환률": "전환율"})
    col(run, o, raw, "DTA_VAL", "value", S.number)
    text(run, o, raw, [("UI_NM", "unit")])
    o["source_statbl_id"] = raw["STATBL_ID"]
    # 단계: 분류ID 앞자리로 상권/집계 구분, 층별 표는 임대료 표의 단계를 전체이름으로 가져온다
    if area == "CLS":
        o["area_level"] = raw["CLS_ID"].map(_level)
    else:
        rent = read(RAW / "rone_rent_raw.csv")
        lv = dict(zip(rent["CLS_FULLNM"].str.strip(), rent["CLS_ID"].map(_level)))
        o["area_level"] = o["area_fullname"].map(lv)
    blank_lv = o["area_level"].isna() | (o["area_level"] == "")
    o.loc[blank_lv, "area_level"] = o.loc[blank_lv, "area_fullname"].map(
        lambda x: "시도" if isinstance(x, str) and x and x != "전국" and ">" not in x else "")
    o["sido"] = o["area_fullname"].str.split(">").str[0]
    run.drop(["DTACYCLE_CD", "GRP_ID", "ITM_ID", "ITM_FULLNM", "WRTTIME_DESC"] + (["GRP_ID", "GRP_NM", "GRP_FULLNM"] if area == "CLS" else []),
             "모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보")
    # D01 상권 이름이 빈 행 → 보류 (기본키를 만들 수 없음)
    noname = o["area_name"].isna()
    run.write(pd.concat([raw[noname].add_prefix("raw_"), o[noname][["quarter", "item", "value"]]], axis=1),
              f"{no:02d}_{out_name}_noname", "review")
    run.rows("행 전체", "상권 이름(area_name)이 빈 값", "hold_missing_key: 보류 파일로 분리(기본키 없음)",
             len(o), int((~noname).sum()), held=int(noname.sum()))
    o = o[~noname]
    # D03 구조 : 항목을 단위가 붙은 값 컬럼으로 펴고, 상권/집계 표를 나눈다
    keys = ["quarter", "area_level", "sido", "area_name", "area_fullname"] + (["floor"] if area == "GRP" else []) + ["source_statbl_id"]
    o["item"] = o["item"].map(VALUE_COL)
    dup = o.duplicated(keys + ["item"], keep=False)
    if dup.any():
        raise SystemExit(f"{ds_id}: 같은 지역·분기·항목이 두 번 있어 펼 수 없음 {int(dup.sum())}")
    wide = o.pivot(index=keys, columns="item", values="value").reset_index()
    wide.columns.name = None
    run.rows("구조", "값 컬럼 하나에 여러 항목(긴 형태)", f"split/pivot: 항목을 단위 붙은 컬럼으로 폄 ({', '.join(c for c in VALUE_COL.values() if c in wide.columns)})",
             len(o), len(wide))
    wide = wide.sort_values(["quarter", "area_fullname"], ascending=[False, True])
    area_t = wide[wide["area_level"] == "상권"]
    region_t = wide[wide["area_level"] != "상권"]
    run.rows("구조", "상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임", "split: 상권 표 / 집계 지역 표로 나눔",
             len(wide), len(wide))
    run.write(area_t, f"{no:02d}_{out_name}_area")
    run.write(region_t, f"{no:02d}_{out_name}_region")
    run.save()
    return run


# ── CS-05 국토부 실거래가 ───────────────────────────────────────
def clean_molit():
    run = Run(5, "CS-05", "국토부 상업업무용 매매 실거래가", ["data/raw/molit_nrg_trade_raw.csv"])
    raw = read(RAW / "molit_nrg_trade_raw.csv")
    run.raw_rows = len(raw)
    o = pd.DataFrame(index=raw.index)
    o["trade_seq"] = range(1, len(raw) + 1)
    col(run, o, raw, "sggCd", "sgg_code", S.code_string, 5)
    text(run, o, raw, [("sggNm", "sgg_name"), ("umdNm", "umd_name"), ("jibun", "masked_jibun")])
    code, res = S.area_code_sgg_umd(o["sgg_code"], o["umd_name"])
    o["area_code"] = code
    run.col("sggCd + umdNm", "area_code", "area_code_sgg_umd", res, raw["umdNm"], code)
    ymd = raw["dealYear"].str.strip() + "-" + raw["dealMonth"].str.strip().str.zfill(2) + "-" + raw["dealDay"].str.strip().str.zfill(2)
    d, res = S.date_iso(ymd)
    o["deal_date"] = d
    run.col("dealYear + dealMonth + dealDay", "deal_date", "date_iso", res, raw["dealYear"], d)
    o["deal_ym"] = o["deal_date"].str[:7]
    col(run, o, raw, "dealAmount", "deal_amount_10k_krw", S.number)
    col(run, o, raw, "buildingAr", "building_area_m2", S.number)
    col(run, o, raw, "plottageAr", "land_area_m2", S.number)
    col(run, o, raw, "floor", "floor", S.number, integer=True)
    col(run, o, raw, "buildYear", "build_year", S.year_int)
    text(run, o, raw, [("buildingType", "building_type"), ("buildingUse", "building_use"), ("landUse", "land_use"),
                       ("buyerGbn", "buyer_type"), ("slerGbn", "seller_type"), ("dealingGbn", "dealing_type"),
                       ("shareDealingType", "share_dealing"), ("estateAgentSggNm", "agent_sgg_name"),
                       ("cdealType", "cancel_type")])
    col(run, o, raw, "cdealDay", "cancel_date", S.date_iso)
    # D02 해제된 거래(cdealType=O) → 보류. 실제로 성립하지 않은 거래라 가격 분석에 쓰지 않는다
    cancel = o["cancel_type"].eq("O").fillna(False)
    run.write(o[cancel], "05_molit_trade_cancelled", "review")
    run.rows("행 전체", "해제된 거래(cdealType = O)", "보류 파일로 분리(성립하지 않은 거래)", len(o), int((~cancel).sum()), held=int(cancel.sum()))
    o = o[~cancel]
    # 완전히 같은 행 : 지우지 않고 묶음 번호 표시 (지번 마스킹 때문에 다른 호실 거래인지 구분 불가)
    body = [c for c in o.columns if c != "trade_seq"]
    g = o.groupby(body, dropna=False, sort=False)["trade_seq"]
    o["same_row_count"] = g.transform("size")
    o["same_row_group"] = g.transform("min").where(o["same_row_count"] > 1)
    n_same = int((o["same_row_count"] > 1).sum())
    run.rows("행 전체", f"완전히 같은 행 {n_same:,}행", "지우지 않고 same_row_group·same_row_count 로 표시(대리키 trade_seq)", len(o), len(o))
    run.write(o, "05_molit_trade")
    run.save()
    return run


# ── SP-01 상권 구획도 ───────────────────────────────────────────
def clean_shp():
    run = Run(6, "SP-01", "부동산원 상권 구획도", ["data/raw/rone_trade_area_shp.zip"])
    z = zipfile.ZipFile(RAW / "rone_trade_area_shp.zip")
    pick = lambda e: next(n for n in z.namelist() if n.lower().endswith(e))  # noqa: E731
    enc = z.read(pick(".cpg")).decode().strip()
    fields, recs = shp.read_dbf(z.read(pick(".dbf")), enc)
    shapes = shp.read_shp(z.read(pick(".shp")))
    run.raw_rows = len(recs)
    raw = pd.DataFrame(recs).astype("string")
    o = pd.DataFrame(index=raw.index)
    col(run, o, raw, "sec_seq", "sec_seq", S.number, integer=True)
    text(run, o, raw, [("sec_nm", "sec_nm")])
    col(run, o, raw, "sec_nm", "sec_nm_norm", S.name_norm)
    col(run, o, raw, "year", "year", S.year_int)
    # 도형 : EPSG:3857 → WGS84, 면적·중심점
    areas, lat, lng = [], [], []
    for rings in shapes:
        r5179 = [[shp.TO_5179.transform(x, y) for x, y in ring] for ring in rings]
        a, cx, cy = shp.area_and_centroid(r5179)
        areas.append(round(a, 1))
        lo, la = shp.FROM_5179.transform(cx, cy) if cx is not None else (None, None)
        lat.append(round(la, 6) if la else pd.NA)
        lng.append(round(lo, 6) if lo else pd.NA)
    o["area_m2"], o["centroid_lat"], o["centroid_lng"] = areas, lat, lng
    run.rows("도형", "좌표계 EPSG:3857(웹 메르카토르)", "coord_wgs84: 중심점을 WGS84 소수점 6자리로, 면적은 EPSG:5179 로 계산 · 도형은 GeoJSON(WGS84)",
             len(o), len(o))
    # D03 한 칸 여러 값 → 상권 × 조사유형
    long = raw[["sec_seq", "buld_nm"]].copy()
    long["survey_type"] = long["buld_nm"].str.split(",")
    long = long.explode("survey_type")
    long["survey_type"] = long["survey_type"].str.strip()
    long["sec_seq"] = pd.to_numeric(long["sec_seq"]).astype(int)
    long["order"] = long.groupby("sec_seq").cumcount() + 1
    multi = int(raw["buld_nm"].str.contains(",").sum())
    run.rows("buld_nm", f"한 칸에 여러 값(쉼표) {multi}개 상권", "split_multi: '상권 × 조사유형' 표로 풂(원문 순서 order 보존)", len(raw), len(raw))
    run.write(o, "06_trade_area")
    run.write(long[["sec_seq", "survey_type", "order"]], "06_trade_area_survey_type")
    # GeoJSON
    shp_geo = ROOT / "data" / "clean" / "06_trade_area.geojson"
    feats = []
    for (_, r), rings in zip(o.iterrows(), shapes):
        polys = []
        for ring in rings:
            r4326 = [[round(v, 6) for v in shp.TO_4326.transform(x, y)] for x, y in ring]
            if shp.signed_area(ring) < 0 or not polys:
                polys.append([r4326])
            else:
                polys[-1].append(r4326)
        feats.append({"type": "Feature", "properties": {"sec_seq": int(r["sec_seq"]), "sec_nm": r["sec_nm"]},
                      "geometry": {"type": "MultiPolygon" if len(polys) > 1 else "Polygon",
                                   "coordinates": polys if len(polys) > 1 else polys[0]}})
    shp_geo.write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False), encoding="utf-8")
    run.outputs.append(dict(kind="clean", file=shp_geo.relative_to(ROOT).as_posix(), rows=len(feats), columns=2))
    run.save()
    return run


# ── ST-01 소진공 상가정보 (시도 파일 16개, 파일마다 나눠 처리) ──────────
SBIZ_COLS = {
    "상가업소번호": "store_id", "상호명": "name", "지점명": "branch",
    "상권업종대분류코드": "cat_l_code", "상권업종대분류명": "cat_l_name", "상권업종중분류코드": "cat_m_code",
    "상권업종중분류명": "cat_m_name", "상권업종소분류코드": "cat_s_code", "상권업종소분류명": "cat_s_name",
    "표준산업분류코드": "ksic_code", "표준산업분류명": "ksic_name", "시도코드": "sido_code", "시도명": "sido_name",
    "시군구코드": "sgg_code", "시군구명": "sgg_name", "행정동코드": "adm_dong_code", "행정동명": "adm_dong_name",
    "법정동코드": "area_code", "법정동명": "legal_dong_name", "지번주소": "jibun_addr", "도로명주소": "road_addr",
    "건물관리번호": "building_mgmt_no", "건물명": "building_name", "신우편번호": "zipcode", "층정보": "floor",
}
SBIZ_DROP = ["지번코드", "대지구분코드", "대지구분명", "지번본번지", "지번부번지", "도로명코드", "도로명", "건물본번지",
             "건물부번지", "구우편번호", "동정보", "호정보"]


def clean_sbiz():
    files = sorted(glob.glob(str(SRAW / "sbiz" / "소상공인시장진흥공단_상가(상권)정보_*_202606.csv")))
    run = Run(7, "ST-01", "소진공 상가(상권)정보", [pathlib.Path(f).relative_to(ROOT).as_posix() for f in files])
    first, total, held_total, seen = True, 0, 0, set()
    for f in files:
        raw = read(f)
        run.raw_rows += len(raw)
        o = pd.DataFrame(index=raw.index)
        col(run, o, raw, "상가업소번호", "store_id", S.code_string, None, allow=r"[A-Z0-9]")
        text(run, o, raw, [("상호명", "name"), ("지점명", "branch"), ("상권업종대분류명", "cat_l_name"),
                           ("상권업종중분류명", "cat_m_name"), ("상권업종소분류명", "cat_s_name"), ("표준산업분류명", "ksic_name"),
                           ("시도명", "sido_name"), ("시군구명", "sgg_name"), ("행정동명", "adm_dong_name"),
                           ("법정동명", "legal_dong_name"), ("지번주소", "jibun_addr"), ("도로명주소", "road_addr"),
                           ("건물명", "building_name"), ("층정보", "floor")])
        col(run, o, raw, "상호명", "name_norm", S.name_norm)
        col(run, o, raw, "상권업종대분류코드", "cat_l_code", S.code_string, 2, allow=r"[A-Z0-9]")
        col(run, o, raw, "상권업종중분류코드", "cat_m_code", S.code_string, 4, allow=r"[A-Z0-9]")
        col(run, o, raw, "상권업종소분류코드", "cat_s_code", S.code_string, 6, allow=r"[A-Z0-9]")
        user, sales, res = S.category_map(o["cat_s_code"])
        o["user_category"], o["sales_category_code"] = user, sales
        run.col("상권업종소분류코드", "user_category", "category_map", res, raw["상권업종소분류코드"], user)
        col(run, o, raw, "표준산업분류코드", "ksic_code", S.code_string, None, allow=r"[A-Z0-9]")
        col(run, o, raw, "시도코드", "sido_code", S.code_string, 2)
        col(run, o, raw, "시군구코드", "sgg_code", S.code_string, 5)
        col(run, o, raw, "행정동코드", "adm_dong_code", S.code_string, 8)
        col(run, o, raw, "법정동코드", "area_code", S.code_string, 10)
        col(run, o, raw, "건물관리번호", "building_mgmt_no", S.code_string, None)
        col(run, o, raw, "신우편번호", "zipcode", S.code_string, 5, zfill=True)
        lat, lng, res = S.coord_wgs84(raw["경도"], raw["위도"], "EPSG:4326")
        o["lat"], o["lng"] = lat, lng
        run.col("경도 + 위도", "lat, lng", "coord_wgs84", res, raw["위도"], lat)
        # D01 상가업소번호 없음 / 중복 → 보류
        bad = o["store_id"].isna() | o["store_id"].isin(seen) | o["store_id"].duplicated(keep="first")
        seen.update(o["store_id"].dropna())
        if bad.any():
            run.append(raw[bad], "07_sbiz_store_bad_id", "review", first=held_total == 0)
            held_total += int(bad.sum())
        run.rows("행 전체", "상가업소번호가 비었거나 겹침", "hold_missing_key / dedupe: 보류 파일로 분리", len(o), int((~bad).sum()), held=int(bad.sum()))
        o = o[~bad][["store_id", "name", "name_norm", "branch", "cat_l_code", "cat_l_name",
                                                       "cat_m_code", "cat_m_name", "cat_s_code", "cat_s_name", "user_category",
                                                       "sales_category_code", "ksic_code", "ksic_name", "sido_code", "sido_name",
                                                       "sgg_code", "sgg_name", "adm_dong_code", "adm_dong_name", "area_code",
                                                       "legal_dong_name", "jibun_addr", "road_addr", "building_mgmt_no",
                                                       "building_name", "zipcode", "floor", "lat", "lng"]]
        run.append(o, "07_sbiz_store", "clean", first=first)
        first = False
        total += len(o)
        print(f"   {pathlib.Path(f).name}: {len(raw):,}행")
    run.register("07_sbiz_store", total, 30)
    if held_total:
        run.register("07_sbiz_store_bad_id", held_total, 39, "review")
    run.drop(SBIZ_DROP, "동정보·호정보는 전부 빈 값, 나머지는 주소·코드 컬럼에 이미 들어 있는 조각 정보")
    run.save()
    return run


# ── ST-02 업종 코드표 ──────────────────────────────────────────
def clean_industry():
    p = SRAW / "sbiz" / "소상공인시장진흥공단_상가(상권)정보 업종코드_20230228.csv"
    run = Run(8, "ST-02", "상권업종 코드표", [p.relative_to(ROOT).as_posix()])
    raw = read(p, enc="cp949")
    run.raw_rows = len(raw)
    run.rows("파일", "인코딩 CP949", "UTF-8(BOM) 로 다시 저장", len(raw), len(raw))
    o = pd.DataFrame(index=raw.index)
    for src, dst, n in [("대분류코드", "cat_l_code", 2), ("중분류코드", "cat_m_code", 4), ("소분류코드", "cat_s_code", 6)]:
        col(run, o, raw, src, dst, S.code_string, n, allow=r"[A-Z0-9]")
    text(run, o, raw, [("대분류명", "cat_l_name"), ("중분류명", "cat_m_name"), ("소분류명", "cat_s_name")])
    user, sales, res = S.category_map(o["cat_s_code"])
    o["user_category"], o["sales_category_code"] = user, sales
    run.col("소분류코드", "user_category", "category_map", res, raw["소분류코드"], user)
    run.write(o[["cat_l_code", "cat_l_name", "cat_m_code", "cat_m_name", "cat_s_code", "cat_s_name", "user_category",
                 "sales_category_code"]], "08_industry_code")
    run.save()
    return run


# ── ST-03·04 인허가 ───────────────────────────────────────────
LICENSE_OUT = ["license_type", "license_id", "name", "name_norm", "business_type", "status", "status_detail", "is_open",
               "license_date", "close_date", "opn_atmy_code", "area_code", "area_match_level", "road_addr", "jibun_addr",
               "area_m2", "lat", "lng", "last_modified"]


def _license(run, raw, kind, m):
    """m : 원본 컬럼 이름표 (영문 API / 한글 파일)"""
    o = pd.DataFrame(index=raw.index)
    o["license_type"] = kind
    col(run, o, raw, m["id"], "license_id", S.code_string, None, allow=r"[0-9-]")
    text(run, o, raw, [(m["name"], "name"), (m["btype"], "business_type"), (m["status"], "status"),
                       (m["detail"], "status_detail"), (m["road"], "road_addr"), (m["jibun"], "jibun_addr")])
    col(run, o, raw, m["name"], "name_norm", S.name_norm)
    o["is_open"] = o["status"].eq("영업/정상").astype("Int64")
    col(run, o, raw, m["lic"], "license_date", S.date_iso)
    col(run, o, raw, m["close"], "close_date", S.date_iso)
    col(run, o, raw, m["code"], "opn_atmy_code", S.code_string, 7)
    addr = raw[m["jibun"]].where(raw[m["jibun"]].str.strip() != "", raw[m["road"]])
    code, level, res = S.area_code_addr(addr)
    o["area_code"], o["area_match_level"] = code, level
    run.col(f"{m['jibun']}(없으면 {m['road']})", "area_code", "area_code_addr", res, addr, code)
    col(run, o, raw, m["area"], "area_m2", S.number)
    lat, lng, res = S.coord_wgs84(raw[m["x"]], raw[m["y"]], "EPSG:5174")
    o["lat"], o["lng"] = lat, lng
    run.col(f"{m['x']} + {m['y']}", "lat, lng", "coord_wgs84", res, raw[m["x"]], lat)
    col(run, o, raw, m["mod"], "last_modified", S.datetime_iso)
    return o[LICENSE_OUT]


API = dict(id="MNG_NO", name="BPLC_NM", btype="BZSTAT_SE_NM", status="SALS_STTS_NM", detail="DTL_SALS_STTS_NM",
           road="ROAD_NM_ADDR", jibun="LOTNO_ADDR", lic="LCPMT_YMD", close="CLSBIZ_YMD", code="OPN_ATMY_GRP_CD",
           area="LCTN_AREA", x="CRD_INFO_X", y="CRD_INFO_Y", mod="LAST_MDFCN_PNT")
KOR = dict(id="관리번호", name="사업장명", btype="업태구분명", status="영업상태명", detail="상세영업상태명", road="도로명주소",
           jibun="지번주소", lic="인허가일자", close="폐업일자", code="개방자치단체코드", area="소재지면적", x="좌표정보X",
           y="좌표정보Y", mod="최종수정시점")


def clean_license_history():
    """ST-03 휴게음식점 전국 전체(영업+폐업) — 최해성 수집. 생존율 분석용 이력."""
    f = sorted(glob.glob(str(SRAW / "localdata" / "rest_cafes_전국_*.jsonl")))[-1]
    run = Run(9, "ST-03", "휴게음식점 인허가 — 전국 전체 이력", [pathlib.Path(f).relative_to(ROOT).as_posix()])
    rows = [json.loads(l) for l in open(f, encoding="utf-8") if l.strip()]
    raw = pd.DataFrame(rows).astype("string").fillna("")
    run.raw_rows = len(raw)
    o = _license(run, raw, "휴게음식점", API)
    run.rows("status", "영업 중과 폐업 이력이 섞임", "is_open 컬럼 추가(영업/정상=1) — 행은 지우지 않음, 경쟁 점포 수에는 is_open=1 만",
             len(o), len(o))
    run.write(o, "09_food_license_rest_history")
    run.save()
    return run


def clean_license_open():
    """ST-03s + ST-04 2026-06-30 영업 중 스냅샷(백승환 GitHub) → 한 표로 합침."""
    files = [(TEAM / "03_휴게음식점_인허가" / "휴게음식점_인허가_20260630.csv", "휴게음식점"),
             (TEAM / "04_일반음식점_인허가" / "일반음식점_인허가_20260630.csv", "일반음식점")]
    run = Run(10, "ST-04", "휴게·일반음식점 인허가 — 2026-06-30 영업 중(통합)", [p.relative_to(ROOT).as_posix() for p, _ in files])
    parts = []
    for p, kind in files:
        raw = read(p)
        run.raw_rows += len(raw)
        parts.append(_license(run, raw, kind, KOR))
    o = pd.concat(parts, ignore_index=True)
    run.rows("행 전체", "휴게·일반음식점이 두 파일로 나뉨", "split 반대: 한 표로 합치고 license_type 컬럼 추가", len(o), len(o))
    # D02 같은 종류 안에서 관리번호 중복 → 최종수정시점 최신 1건, 나머지는 보류
    o["_mod"] = pd.to_datetime(o["last_modified"], errors="coerce")
    o = o.sort_values(["license_type", "license_id", "_mod"], kind="stable")
    dup = o.duplicated(["license_type", "license_id"], keep="last")
    run.write(o[dup].drop(columns="_mod"), "10_food_license_open_dup", "review")
    run.rows("행 전체", "같은 종류 안에서 관리번호(license_id) 중복", "dedupe_latest: 최종수정시점 최신 1건만 남기고 보류 파일로",
             len(o), int((~dup).sum()), held=int(dup.sum()))
    o = o[~dup].drop(columns="_mod")
    run.write(o, "10_food_license_open")
    run.save()
    return run


# ── ST-05 서울 점포-행정동 ─────────────────────────────────────
def clean_seoul_store():
    p = sorted(glob.glob(str(SRAW / "seoul" / "서울시 상권분석서비스(점포-행정동)_*.csv")))[-1]
    run = Run(11, "ST-05", "서울 상권분석서비스 점포-행정동", [pathlib.Path(p).relative_to(ROOT).as_posix()])
    raw = read(p, enc="cp949")
    run.raw_rows = len(raw)
    run.rows("파일", "인코딩 CP949", "UTF-8(BOM) 로 다시 저장", len(raw), len(raw))
    o = pd.DataFrame(index=raw.index)
    col(run, o, raw, "기준_년분기_코드", "quarter", S.quarter_iso)
    col(run, o, raw, "행정동_코드", "adm_dong_code", S.code_string, 8)
    col(run, o, raw, "서비스_업종_코드", "service_code", S.code_string, 8, allow=r"[A-Z0-9]")
    text(run, o, raw, [("행정동_코드_명", "adm_dong_name"), ("서비스_업종_코드_명", "service_name")])
    for src, dst in [("전체_점포_수", "store_cnt"), ("일반_점포_수", "general_store_cnt"), ("프랜차이즈_점포_수", "franchise_store_cnt"),
                     ("개업_점포_수", "open_store_cnt"), ("폐업_점포_수", "close_store_cnt")]:
        col(run, o, raw, src, dst, S.number, integer=True)
    col(run, o, raw, "개업_율", "open_rate_pct", S.number)
    col(run, o, raw, "폐업_률", "close_rate_pct", S.number)
    run.rows("open_rate_pct, close_rate_pct", "비율 컬럼", "값은 그대로 둠 — 지역·업종을 합칠 때는 점포 수로 다시 계산(규칙서에 기록)", len(o), len(o))
    run.write(o, "11_seoul_store_dong")
    run.save()
    return run


# ── DM-01~05 수요 ─────────────────────────────────────────────
def clean_population():
    files = sorted(glob.glob(str(RAW / "demand_api" / "first_run" / "population" / "*" / "population_raw.csv")))
    run = Run(12, "DM-01", "행정동 성별·연령별 주민등록 인구", [f"data/raw/demand_api/first_run/population/*/population_raw.csv ({len(files)}개)"])
    first, total = True, 0
    order = None
    for f in files:
        raw = read(f)
        run.raw_rows += len(raw)
        o = pd.DataFrame(index=raw.index)
        col(run, o, raw, "행정기관코드", "adm_code", S.code_string, 10)
        col(run, o, raw, "기준연월", "year_month", S.month_iso)
        text(run, o, raw, [("시도명", "sido_name"), ("시군구명", "sgg_name"), ("읍면동명", "dong_name")])
        o["adm_dong_code"] = o["adm_code"].where(o["adm_code"].str.endswith("00"), pd.NA).str[:8]
        col(run, o, raw, "계", "total", S.number, integer=True)
        col(run, o, raw, "남자", "male", S.number, integer=True)
        col(run, o, raw, "여자", "female", S.number, integer=True)
        ages = {}
        for c in raw.columns:
            mm = pd.Series([c]).str.extract(r"^(?:만)?\s*(\d+)\s*세\s*(이상)?\s*(남자|여자)$").iloc[0]
            if pd.notna(mm[0]):
                ages[c] = f"age_{int(mm[0]):03d}{'_plus' if pd.notna(mm[1]) else ''}_{'male' if mm[2] == '남자' else 'female'}"
        for c, dst in ages.items():
            o[dst] = S.number(raw[c], integer=True)[0]
        if order is None:
            order = list(o.columns[:9]) + sorted(ages.values())
            run.rows("나이 컬럼", f"월마다 컬럼 순서·표기(만0세남자 / 0세남자) 다름 {len(ages)}개", r"정규식 ^(만)?(\d+)세(이상)?(남자|여자)$ → age_NNN_sex 로 통일",
                     len(o), len(o))
        o = o.reindex(columns=order)
        run.append(o, "12_population", first=first)
        first = False
        total += len(o)
    run.register("12_population", total, len(order))
    run.save()
    return run


def clean_sgis():
    f = sorted(glob.glob(str(RAW / "demand_api" / "first_run" / "sgis" / "*" / "sgis_company_raw.csv")))[-1]
    run = Run(13, "DM-02", "SGIS 사업체·종사자(읍면동)", [pathlib.Path(f).relative_to(ROOT).as_posix()])
    raw = read(f)
    run.raw_rows = len(raw)
    o = pd.DataFrame(index=raw.index)
    col(run, o, raw, "adm_cd", "stat_dong_code", S.code_string, 8)
    text(run, o, raw, [("adm_nm", "dong_name")])
    o["year"] = pathlib.Path(f).parent.name
    o["stat_sgg_code"] = o["stat_dong_code"].str[:5]
    for src, dst in [("corp_cnt", "corp_cnt"), ("tot_worker", "worker_cnt"), ("all_corp_cnt", "sgg_corp_cnt"),
                     ("all_worker_cnt", "sgg_worker_cnt")]:
        col(run, o, raw, src, dst, S.number, integer=True)
    # 구조 : 시군구 합계가 모든 읍면동 행에 반복 → 시군구 합계 표로 분리
    g = o.groupby(["stat_sgg_code", "year"])[["sgg_corp_cnt", "sgg_worker_cnt"]].nunique()
    if (g > 1).any().any():
        raise SystemExit("DM-02: 같은 시군구 안에서 합계 값이 다름")
    sgg = o.groupby(["stat_sgg_code", "year"], as_index=False).agg(
        sgg_corp_cnt=("sgg_corp_cnt", "first"), sgg_worker_cnt=("sgg_worker_cnt", "first"), dong_count=("stat_dong_code", "size"))
    run.rows("sgg_corp_cnt, sgg_worker_cnt", "시군구 합계가 모든 읍면동 행에 반복(한 표에 두 단위)",
             f"split: 시군구 합계 표({len(sgg)}행)로 분리, 읍면동 표에서는 뺌", len(o), len(o))
    run.write(o[["stat_dong_code", "stat_sgg_code", "dong_name", "year", "corp_cnt", "worker_cnt"]], "13_sgis_dong")
    run.write(sgg, "13_sgis_sigungu_total")
    run.save()
    return run


def _seoul_wide(no, ds_id, title, fname, out, key_extra):
    f = RAW / "demand_api" / "first_run" / fname
    run = Run(no, ds_id, title, [f.relative_to(ROOT).as_posix()])
    raw = read(f)
    run.raw_rows = len(raw)
    o = pd.DataFrame(index=raw.index)
    col(run, o, raw, "STDR_YYQU_CD", "quarter", S.quarter_iso)
    col(run, o, raw, "ADSTRD_CD", "adm_dong_code", S.code_string, 8)
    text(run, o, raw, [("ADSTRD_CD_NM", "adm_dong_name")])
    for src, dst in key_extra:
        if dst.endswith("_code"):
            col(run, o, raw, src, dst, S.code_string, 8, allow=r"[A-Z0-9]")
        else:
            col(run, o, raw, src, dst, S.trim_text)
    review = []
    for c in raw.columns:
        if c.endswith("_AMT") or c.endswith("_CO"):
            dst = c.lower()
            v = col(run, o, raw, c, dst, S.number, integer=True)
            nn, res = S.non_negative(v)
            if res.invalid:
                review.append(pd.concat([o.loc[v.lt(0).fillna(False), ["quarter", "adm_dong_code"] + [d for _, d in key_extra]],
                                         pd.DataFrame({"column": dst, "raw_value": v[v.lt(0).fillna(False)]})], axis=1))
            o[dst] = nn
            run.col(dst, dst, "non_negative", res, v, nn, cond="값 < 0")
    if review:
        run.write(pd.concat(review), f"{no}_{out}_negative", "review")
    run.write(o, f"{no}_{out}")
    run.save()
    return run


def clean_sales():
    return _seoul_wide(14, "DM-03", "서울 추정매출-행정동", "sales/seoul_sales_raw.csv", "seoul_sales",
                       [("SVC_INDUTY_CD", "service_code"), ("SVC_INDUTY_CD_NM", "service_name")])


def clean_street_pop():
    return _seoul_wide(15, "DM-04", "서울 길단위인구-행정동", "floating/seoul_floating_raw.csv", "seoul_street_population", [])


def clean_station():
    f = RAW / "demand_api" / "first_run" / "stations" / "seoul_stations_raw.csv"
    run = Run(16, "DM-05", "서울 역사마스터", [f.relative_to(ROOT).as_posix()])
    raw = read(f)
    run.raw_rows = len(raw)
    o = pd.DataFrame(index=raw.index)
    col(run, o, raw, "BLDN_ID", "station_id", S.code_string, 4)
    text(run, o, raw, [("BLDN_NM", "name"), ("ROUTE", "line")])
    col(run, o, raw, "BLDN_NM", "name_norm", S.name_norm)
    lat, lng, res = S.coord_wgs84(raw["LOT"], raw["LAT"], "EPSG:4326")
    o["lat"], o["lng"] = lat, lng
    run.col("LOT + LAT", "lat, lng", "coord_wgs84", res, raw["LAT"], lat)
    run.rows("station_id", "역 이름 하나에 노선별 ID 여러 개(예: 홍대입구 3개)", "기본키 = station_id, name 은 키로 쓰지 않음", len(o), len(o))
    run.write(o, "16_station")
    run.save()
    return run


ALL = {
    "CS-01": lambda: clean_rone("CS-01"), "CS-02": lambda: clean_rone("CS-02"),
    "CS-03": lambda: clean_rone("CS-03"), "CS-04": lambda: clean_rone("CS-04"),
    "CS-05": clean_molit, "SP-01": clean_shp, "ST-01": clean_sbiz, "ST-02": clean_industry,
    "ST-03": clean_license_history, "ST-04": clean_license_open, "ST-05": clean_seoul_store,
    "DM-01": clean_population, "DM-02": clean_sgis, "DM-03": clean_sales, "DM-04": clean_street_pop, "DM-05": clean_station,
}
