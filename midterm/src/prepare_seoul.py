# 1단계 (서울판): 6장 정제본 → input_seoul/{시군구코드5}/ — 구마다 마포구 input/ 과 같은 모양의 입력을 만든다.
#   python src/prepare_seoul.py <정제본 폴더> <seoul_12_16.zip> <법정동코드 zip(bjd_code_full.zip)> [시군구코드 ...]
# 정제본은 읽기만 한다. 값은 바꾸지 않고 행만 고른다. 큰 파일은 한 번만 읽고, 상권 공간 조인도 서울 전체에 한 번만 한다.
import sys, json, pathlib, zipfile, io
import pandas as pd
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

HERE = pathlib.Path(__file__).resolve().parents[1]
ROOT = HERE / "input_seoul"


def read(p, **kw):
    return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig", **kw)


def save(df, folder, name):
    folder.mkdir(parents=True, exist_ok=True)
    df.to_csv(folder / name, index=False, encoding="utf-8-sig")


def main(clean, zip_12_16, bjd_zip, *only):
    clean = pathlib.Path(clean)
    print("정제본 읽기 (서울만)")
    stores = read(clean / "07_sbiz_store.csv")
    seoul = stores[stores["sido_code"] == "11"]
    gus = seoul[["sgg_code", "sgg_name"]].drop_duplicates().sort_values("sgg_code")
    if only:
        gus = gus[gus["sgg_code"].isin(only)]
    print(f"  7번 서울 점포 {len(seoul):,}행 · 시군구 {len(gus)}곳")

    # 6 상권 × 7 점포 공간 조인 (서울 전체 한 번). 상권마다 "경계 안 점포의 행정동별 비율"을 구한다 (마포구판과 같은 방식)
    gj = json.load(open(clean / "06_trade_area.geojson", encoding="utf-8"))
    keys = [str(f["properties"]["sec_seq"]) for f in gj["features"]]
    tree = STRtree([shape(f["geometry"]) for f in gj["features"]])
    rows = []
    for adm, admnm, sgg, lat, lng in zip(seoul["adm_dong_code"], seoul["adm_dong_name"], seoul["sgg_code"], seoul["lat"], seoul["lng"]):
        if not lat or not lng:
            continue
        for j in tree.query(Point(float(lng), float(lat)), predicate="within"):
            rows.append((keys[j], adm, admnm, sgg))
    hit = pd.DataFrame(rows, columns=["sec_seq", "adm_dong_code", "adm_dong_name", "sgg_code"])
    share_all = hit.groupby(["sec_seq", "adm_dong_code", "adm_dong_name", "sgg_code"]).size().rename("store_n").reset_index()
    share_all["sec_store_total"] = share_all.groupby("sec_seq")["store_n"].transform("sum")
    share_all["share_pct"] = (share_all["store_n"] / share_all["sec_store_total"] * 100).round(1)
    print(f"  상권 안 점포 {len(hit):,}건 · 상권 {hit['sec_seq'].nunique()}곳")

    ta = read(clean / "06_trade_area.csv")
    rone = {stem: read(clean / f"{stem}.csv") for stem in ("01_rone_rent_area", "02_rone_floor_area", "03_rone_vacancy_area", "04_rone_convrate_area")}
    trades = read(clean / "05_molit_trade.csv")
    trades = trades[trades["sgg_code"].str.startswith("11")]
    ind = read(clean / "08_industry_code.csv")
    permits = read(clean / "10_food_license_open.csv")
    permits = permits[permits["area_code"].str.startswith("11")]
    svc = read(clean / "11_seoul_store_dong.csv")
    with zipfile.ZipFile(bjd_zip) as z:
        raw = z.read(z.namelist()[0])
    ref = pd.read_csv(io.BytesIO(raw), sep="\t", dtype=str, encoding="cp949", keep_default_na=False)
    ref.columns = ["area_code", "full_name", "status"]
    with zipfile.ZipFile(zip_12_16) as z:
        z12 = {n: read(io.BytesIO(z.read(n))) for n in z.namelist()}
    pop, sgis, sales, flow, stations = (z12["12_population_seoul.csv"], z12["13_sgis_dong_seoul.csv"], z12["14_seoul_sales_seoul.csv"],
                                        z12["15_seoul_street_population_seoul.csv"], z12["16_station_all.csv"])

    for sgg, name in zip(gus["sgg_code"], gus["sgg_name"]):
        out = ROOT / sgg
        secs = sorted(hit.loc[hit["sgg_code"] == sgg, "sec_seq"].unique(), key=int)
        save(share_all[share_all["sec_seq"].isin(secs)], out, "06_trade_area_dong_share.csv")
        save(ta[ta["sec_seq"].isin(secs)], out, "06_trade_area.csv")
        feats = [f for f in gj["features"] if str(f["properties"]["sec_seq"]) in secs]
        (out / "06_trade_area.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False), encoding="utf-8")
        names = set(ta.loc[ta["sec_seq"].isin(secs), "sec_nm"])
        for stem, d in rone.items():
            save(d[(d["sido"] == "서울") & d["area_name"].isin(names)], out, f"{stem}.csv")
        save(trades[trades["sgg_code"] == sgg], out, "05_molit_trade.csv")
        save(stores[stores["sgg_code"] == sgg], out, "07_sbiz_store.csv")
        save(ind, out, "08_industry_code.csv")
        save(permits[permits["area_code"].str.startswith(sgg)], out, "10_food_license_open.csv")
        save(svc[svc["adm_dong_code"].str.startswith(sgg)], out, "11_seoul_store_dong.csv")
        save(ref[ref["area_code"].str.startswith(sgg) & (ref["status"] == "존재")], out, "ref_legal_dong.csv")
        save(pop[pop["adm_code"].str.startswith(sgg)], out, "12_population.csv")
        save(sgis, out, "13_sgis_dong_seoul.csv")
        save(sales[sales["adm_dong_code"].str.startswith(sgg)], out, "14_seoul_sales.csv")
        save(flow[flow["adm_dong_code"].str.startswith(sgg)], out, "15_seoul_street_population.csv")
        save(stations, out, "16_station_all.csv")
        print(f"  {sgg} {name}: 점포 {int((stores['sgg_code'] == sgg).sum()):,} · 상권 {len(secs)}")


if __name__ == "__main__":
    main(*sys.argv[1:])
