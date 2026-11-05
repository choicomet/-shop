# 12~16번(조준영 담당) 정제본에서 마포구 행만 뽑아 작은 파일로 만든다. 원본·정제본은 읽기만 한다.
# 실행 (저장소 루트 C:\github Work\#shop 에서):
#   shop-data\.venv\Scripts\python.exe extract_mapo_12_16.py
# 결과: mapo_12_16.zip (같은 폴더). 이 zip 파일을 Claude 쓰레드에 그대로 올려 주면 된다.
import pathlib, zipfile, io
import pandas as pd

ROOT = pathlib.Path(".")
CLEAN = ROOT / "data" / "clean"
MAPO_ADM = "11440"          # 행안부 행정동 코드 앞 5자리 = 마포구


def read(name):
    p = CLEAN / name
    if not p.exists():
        raise SystemExit(f"없음: {p}  (저장소 루트에서 실행했는지 확인)")
    return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")


out = {}
d = read("12_population.csv")
out["12_population_mapo.csv"] = d[d["adm_code"].str.startswith(MAPO_ADM)]
d = read("13_sgis_dong.csv")
out["13_sgis_dong_seoul.csv"] = d[d["stat_dong_code"].str.startswith("11")]   # SGIS 코드는 행안부와 체계가 달라 서울 전체를 가져와 이름으로 맞춘다
d = read("14_seoul_sales.csv")
out["14_seoul_sales_mapo.csv"] = d[d["adm_dong_code"].str.startswith(MAPO_ADM)]
d = read("15_seoul_street_population.csv")
out["15_seoul_street_population_mapo.csv"] = d[d["adm_dong_code"].str.startswith(MAPO_ADM)]
out["16_station_all.csv"] = read("16_station.csv")                             # 784행뿐이라 전체

with zipfile.ZipFile("mapo_12_16.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for name, df in out.items():
        buf = io.StringIO()
        df.to_csv(buf, index=False)
        z.writestr(name, buf.getvalue().encode("utf-8-sig"))
        print(f"{name}: {len(df):,}행 x {df.shape[1]}열")
print("완료 -> mapo_12_16.zip")
