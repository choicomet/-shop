# 1단계: 6장 정제본(data/clean)에서 마포구 행만 골라 input/ 에 작은 CSV로 저장한다.
#   python src/prepare_inputs.py <정제본 폴더> [mapo_12_16.zip]
# 정제본은 읽기만 한다. 값은 바꾸지 않고 행·컬럼만 고른다.
import sys, json, pathlib, zipfile, io
import pandas as pd
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

HERE = pathlib.Path(__file__).resolve().parents[1]
OUT = HERE / "input"
SGG = "11440"               # 마포구 (행안부 코드 앞 5자리)
SGG_NAME = "마포구"


def read(p, **kw):
    return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig", **kw)


def save(df, name):
    OUT.mkdir(exist_ok=True)
    df.to_csv(OUT / name, index=False, encoding="utf-8-sig")
    print(f"  {name}: {len(df):,}행")


def main(clean, zip_12_16=None):
    clean = pathlib.Path(clean)
    print("1~11번 (정제본에서 마포구만)")
    # 6 상권 구획: 마포구 점포가 하나라도 들어 있는 상권만
    gj = json.load(open(clean / "06_trade_area.geojson", encoding="utf-8"))
    stores = read(clean / "07_sbiz_store.csv")
    seoul = stores[stores["sido_code"] == "11"]
    keys = [f["properties"]["sec_seq"] for f in gj["features"]]
    geoms = [shape(f["geometry"]) for f in gj["features"]]
    tree = STRtree(geoms)
    rows = []
    for adm, admnm, sgg, lat, lng in zip(seoul["adm_dong_code"], seoul["adm_dong_name"], seoul["sgg_code"], seoul["lat"], seoul["lng"]):
        if not lat or not lng:
            continue
        for j in tree.query(Point(float(lng), float(lat)), predicate="within"):
            rows.append((str(keys[j]), adm, admnm, sgg))
    hit = pd.DataFrame(rows, columns=["sec_seq", "adm_dong_code", "adm_dong_name", "sgg_code"])
    mapo_secs = sorted(hit.loc[hit["sgg_code"] == SGG, "sec_seq"].unique(), key=int)
    share = hit[hit["sec_seq"].isin(mapo_secs)].groupby(["sec_seq", "adm_dong_code", "adm_dong_name", "sgg_code"]).size().rename("store_n").reset_index()
    share["sec_store_total"] = share.groupby("sec_seq")["store_n"].transform("sum")
    share["share_pct"] = (share["store_n"] / share["sec_store_total"] * 100).round(1)
    save(share, "06_trade_area_dong_share.csv")
    ta = read(clean / "06_trade_area.csv")
    save(ta[ta["sec_seq"].isin(mapo_secs)], "06_trade_area.csv")
    feats = [f for f in gj["features"] if str(f["properties"]["sec_seq"]) in mapo_secs]
    (OUT / "06_trade_area.geojson").write_text(json.dumps({"type": "FeatureCollection", "features": feats}, ensure_ascii=False), encoding="utf-8")
    names = set(ta.loc[ta["sec_seq"].isin(mapo_secs), "sec_nm"])
    for no, stem in [(1, "01_rone_rent_area"), (2, "02_rone_floor_area"), (3, "03_rone_vacancy_area"), (4, "04_rone_convrate_area")]:
        d = read(clean / f"{stem}.csv")
        save(d[(d["sido"] == "서울") & d["area_name"].isin(names)], f"{stem}.csv")
    d = read(clean / "05_molit_trade.csv")
    save(d[d["sgg_code"] == SGG], "05_molit_trade.csv")
    save(stores[stores["sgg_code"] == SGG], "07_sbiz_store.csv")
    save(read(clean / "08_industry_code.csv"), "08_industry_code.csv")
    d = read(clean / "10_food_license_open.csv")
    save(d[d["area_code"].str.startswith(SGG)], "10_food_license_open.csv")
    d = read(clean / "11_seoul_store_dong.csv")
    save(d[d["adm_dong_code"].str.startswith(SGG)], "11_seoul_store_dong.csv")
    if zip_12_16:
        print("12~16번 (노트북에서 뽑은 zip)")
        with zipfile.ZipFile(zip_12_16) as z:
            for n in z.namelist():
                save(read(io.BytesIO(z.read(n))), n)


if __name__ == "__main__":
    main(*sys.argv[1:])
