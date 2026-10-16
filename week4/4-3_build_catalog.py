# 실습 4-3 : 데이터 카탈로그 (P3) + 메타데이터 트리플
# 저장소 루트(C:\github Work\#shop)에서 실행한다.
#   python week4/4-3_build_catalog.py
#
# 입력  data/raw/ 의 원본 파일 (행 수·컬럼은 원본 기준, 원본은 읽기만 한다)
# 출력  data/datasets.csv        고정 11컬럼 카탈로그 (MASTER_SPEC §5.2)
#       data/datasets.ttl        10~11장에서 쓸 메타데이터 트리플
#       data/_catalog_report.txt 승인 기준 점검 결과
#
# linking_keys : K1 행정구역코드 · K2 좌표 · K3 도로명주소 · K4 시간 · K5 분류코드

import sys
import pathlib
import datetime

import pandas as pd

ROOT     = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR  = ROOT / "data" / "raw"
OUT_CSV  = ROOT / "data" / "datasets.csv"
OUT_TTL  = ROOT / "data" / "datasets.ttl"
REPORT   = ROOT / "data" / "_catalog_report.txt"

COLS = ["dataset_id", "title", "provider", "portal_url", "api_or_file", "license",
        "retrieved_at", "row_count", "key_columns", "linking_keys", "notes"]

# 컬럼명에서 연결키를 추정하는 규칙 (추정은 '후보 제안'일 뿐, 아래 LINKING_KEYS 로 확정한다)
KEY_PATTERNS = {
    "K1": ["법정동코드", "행정동코드", "시군구코드", "지역코드", "sgg_cd", "sggcd", "adm_cd"],
    "K2": ["위도", "경도", "lat", "lng", "lon", "x좌표", "y좌표", "geometry"],
    "K3": ["도로명주소", "소재지도로명", "주소", "addr"],
    "K4": ["일자", "날짜", "연도", "분기", "기간", "contract_ym", "contract_date",
           "year", "quarter", "wrttime", "date"],
    "K5": ["분류", "업종", "유형", "용도", "type", "use", "cat"],
}

# ── 사람이 직접 확인해 채우는 항목 ───────────────────────────────
# license 와 portal_url 은 자동 추정 금지 항목이다. 아래 값은 해당 상세 페이지에서
# '이용허락범위' 를 직접 열어 확인한 뒤 적는다. 확인 전에는 빈 문자열로 둔다.
# (2026-10-08 확인) CS-01~04: R-ONE 자체 Open API 로 받음 → R-ONE Open API 소개 페이지,
#   license 는 R-ONE 서비스이용약관(https://www.reb.or.kr/r-one/portal/intro/userAgreementPage.do) 제10조 ②.
#   CS-05·SP-01: data.go.kr 상세 페이지(15126463·15086933)의 '이용허락범위 제한 없음'.
META = {
    "CS-01": {
        "title": "한국부동산원_상업용부동산 임대동향조사_지역별 임대료(소규모 상가)",
        "provider": "한국부동산원",
        "portal_url": "https://www.reb.or.kr/r-one/portal/openapi/openApiIntroPage.do",
        "api_or_file": "api",
        "license": "R-ONE 서비스이용약관 제10조: 저작자·출처(한국부동산원) 표시 조건으로 자유 이용",
        "key_columns": "STATBL_ID;WRTTIME_IDTFR_ID;CLS_ID;ITM_ID",
        "notes": "인코딩 UTF-8(BOM). 단위 천원/㎡(전용+공용). 2015Q1~2026Q2 (시기별 통계표 7개를 이어 붙임). 상권명은 행정코드가 아니라 SP-01 구획도로 연결",
    },
    "CS-02": {
        "title": "한국부동산원_상업용부동산 임대동향조사_층별 임대료 및 효용비율(소규모 상가)",
        "provider": "한국부동산원",
        "portal_url": "https://www.reb.or.kr/r-one/portal/openapi/openApiIntroPage.do",
        "api_or_file": "api",
        "license": "R-ONE 서비스이용약관 제10조: 저작자·출처(한국부동산원) 표시 조건으로 자유 이용",
        "key_columns": "STATBL_ID;WRTTIME_IDTFR_ID;GRP_ID;CLS_ID;ITM_ID",
        "notes": "인코딩 UTF-8(BOM). 층 코드 1=지하1층 2=1층 3=2층. 효용비율 %(1층=100), 임대료 천원/㎡",
    },
    "CS-03": {
        "title": "한국부동산원_상업용부동산 임대동향조사_지역별 공실률(소규모 상가)",
        "provider": "한국부동산원",
        "portal_url": "https://www.reb.or.kr/r-one/portal/openapi/openApiIntroPage.do",
        "api_or_file": "api",
        "license": "R-ONE 서비스이용약관 제10조: 저작자·출처(한국부동산원) 표시 조건으로 자유 이용",
        "key_columns": "STATBL_ID;WRTTIME_IDTFR_ID;CLS_ID;ITM_ID",
        "notes": "인코딩 UTF-8(BOM). 단위 %",
    },
    "CS-04": {
        "title": "한국부동산원_상업용부동산 임대동향조사_지역별 전환율(소규모 상가)",
        "provider": "한국부동산원",
        "portal_url": "https://www.reb.or.kr/r-one/portal/openapi/openApiIntroPage.do",
        "api_or_file": "api",
        "license": "R-ONE 서비스이용약관 제10조: 저작자·출처(한국부동산원) 표시 조건으로 자유 이용",
        "key_columns": "STATBL_ID;WRTTIME_IDTFR_ID;CLS_ID;ITM_ID",
        "notes": "인코딩 UTF-8(BOM). 단위 %. 보증금↔월세 환산에 사용",
    },
    "CS-05": {
        "title": "국토교통부_상업업무용 부동산 매매 실거래가 자료",
        "provider": "국토교통부",
        "portal_url": "https://www.data.go.kr/data/15126463/openapi.do",
        "api_or_file": "api",
        "license": "이용허락범위 제한 없음",
        "key_columns": "sggCd;umdNm;dealYear;dealMonth;dealDay",
        "notes": "인코딩 UTF-8(BOM). 수집 완료(요청 66,981건 totalCount 일치). REST/XML. 전국 현재 시군구 269개 × 2006-01~2026-09. 거래금액 만원. "
                 "지번 마스킹으로 점포 단위 연결 불가. 완전 동일 행 반복 있음(원문 보존)",
    },
    "SP-01": {
        "title": "한국부동산원_상업용부동산 임대동향조사_전국 17개시도 상권 구획도",
        "provider": "한국부동산원",
        "portal_url": "https://www.data.go.kr/data/15086933/fileData.do",
        "api_or_file": "file",
        "license": "이용허락범위 제한 없음",
        "key_columns": "sec_seq;sec_nm",
        "notes": "인코딩 UTF-8(.cpg). SHP(ZIP). OpenAPI 가 없어 파일로 받음. 좌표계는 .prj 로 확인해 적는다",
    },
}

# 실제 컬럼을 열어 보고 확정한 연결키 (자동 추정값은 참고용으로만 출력한다)
LINKING_KEYS = {
    "CS-01": "K4",
    "CS-02": "K4",
    "CS-03": "K4",
    "CS-04": "K4",
    "CS-05": "K1;K4",
    "SP-01": "K2;K4",
}

# dataset_id → data/raw 안의 파일명 (행 수를 셀 대상)
RAW_FILES = {
    "CS-01": "rone_rent_raw.csv",
    "CS-02": "rone_floor_raw.csv",
    "CS-03": "rone_vacancy_raw.csv",
    "CS-04": "rone_convrate_raw.csv",
    "CS-05": "molit_nrg_trade_raw.csv",
    "SP-01": "rone_trade_area_shp.zip",
}


def guess_keys(columns):
    """컬럼명으로 K1~K5 후보를 추정하고 근거 컬럼을 함께 돌려준다."""
    hits, evidence = [], {}
    low = [str(c).lower() for c in columns]
    for key, pats in KEY_PATTERNS.items():
        matched = [columns[i] for i, c in enumerate(low)
                   if any(p.lower() in c for p in pats)]
        if matched:
            hits.append(key)
            evidence[key] = matched
    return ";".join(sorted(hits)), evidence


# 실제로 받은 날짜 — data/raw/rone/_collect_log.csv (2026-10-07) · rone_trade_area_manifest.txt (2026-10-07)
#                   · data/raw/molit_nrg/_collect_log.csv 마지막 collected_at (2026-10-16, 전체 수집 완료)
RETRIEVED = {"CS-01": "2026-10-07", "CS-02": "2026-10-07", "CS-03": "2026-10-07", "CS-04": "2026-10-07",
             "CS-05": "2026-10-16", "SP-01": "2026-10-07"}


def count_rows(path: pathlib.Path):
    """CSV 는 행 수를, SHP ZIP 은 구획(.dbf 레코드) 수를 센다."""
    if path.suffix.lower() == ".csv":
        return len(pd.read_csv(path, dtype=str, encoding="utf-8-sig"))
    if path.suffix.lower() == ".zip":
        import zipfile
        import struct
        with zipfile.ZipFile(path) as z:
            dbf = [n for n in z.namelist() if n.lower().endswith(".dbf")]
            if not dbf:
                return ""
            with z.open(dbf[0]) as f:
                header = f.read(8)
            return struct.unpack("<I", header[4:8])[0]
    return ""


def main():
    rows, notes_lines = [], []
    today = datetime.date.today().isoformat()

    for ds_id, meta in META.items():
        fname = RAW_FILES.get(ds_id, "")
        path = RAW_DIR / fname
        if not path.exists():
            notes_lines.append(f"  [빠짐] {ds_id} : {fname} 가 data/raw 에 없어 카탈로그에서 제외")
            continue

        n = count_rows(path)
        if path.suffix.lower() == ".csv":
            cols = pd.read_csv(path, dtype=str, nrows=5, encoding="utf-8-sig").columns.tolist()
            guessed, evidence = guess_keys(cols)
            print(f"[{fname}] {n:,}행")
            print("  컬럼:", cols[:12])
            print("  추정 연결키:", guessed or "(없음)", "근거:", evidence)
            print("  확정 연결키:", LINKING_KEYS[ds_id],
                  "← 실제 값을 열어 보고 정한 값" +
                  ("" if guessed == LINKING_KEYS[ds_id] else f" (추정 {guessed or '없음'} 과 다름)"))
        else:
            print(f"[{fname}] 구획 {n}개 (SHP)")

        rows.append({
            "dataset_id": ds_id,
            "title": meta["title"],
            "provider": meta["provider"],
            "portal_url": meta["portal_url"],
            "api_or_file": meta["api_or_file"],
            "license": meta["license"],
            # 수집 기록(_collect_log.csv · manifest)의 날짜. 기록이 없으면 원본 파일 저장 날짜
            # (파일 날짜는 git 복원 때 바뀔 수 있어 기록을 먼저 쓴다)
            "retrieved_at": RETRIEVED.get(ds_id) or datetime.date.fromtimestamp(path.stat().st_mtime).isoformat(),
            "row_count": n,
            "key_columns": meta["key_columns"],
            "linking_keys": LINKING_KEYS[ds_id],
            "notes": meta["notes"],
        })

    if not rows:
        sys.exit("data/raw 에 원본이 없습니다. 먼저 4-1 수집 코드를 돌려 주세요.")

    cat = pd.DataFrame(rows)[COLS]
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    cat.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    # ── 승인 기준 자동 점검 (MASTER_SPEC §2.3) ──────────────────
    n_ds      = len(cat)
    with_key  = int((cat["linking_keys"].fillna("") != "").sum())
    has_time  = int(cat["linking_keys"].fillna("").str.contains("K4").sum())
    providers = cat["provider"].nunique()
    shared    = {}
    for keys in cat["linking_keys"]:
        for k in str(keys).split(";"):
            if k:
                shared[k] = shared.get(k, 0) + 1
    max_shared = max(shared.values()) if shared else 0
    no_license = cat.loc[cat["license"].fillna("") == "", "dataset_id"].tolist()
    no_url     = cat.loc[cat["portal_url"].fillna("") == "", "dataset_id"].tolist()
    passed = n_ds >= 3 and with_key >= 2 and has_time >= 1 and max_shared >= 2

    report = [
        f"데이터셋 {n_ds}종 / 연결키 보유 {with_key}종 / K4(시간) 보유 {has_time}종",
        f"같은 연결키를 공유하는 최대 데이터셋 수: {max_shared}  ({shared})",
        f"기관 수: {providers}",
        f"판정: {'통과' if passed else '보완 필요'}",
        "",
        "사람이 직접 채워야 하는 항목 (자동 추정 금지)",
        f"  license 가 빈 데이터셋   : {no_license or '없음'}",
        f"  portal_url 이 빈 데이터셋: {no_url or '없음'}",
    ]
    if notes_lines:
        report += ["", "카탈로그에서 빠진 것"] + notes_lines
    text = "\n".join(report)
    REPORT.write_text(text, encoding="utf-8")

    # ── 메타데이터 트리플 (10~11장에서 쓸 형태) ──────────────────
    ttl = [
        "@prefix kgo:   <https://example.ac.kr/kg/2026/ontology#> .",
        "@prefix dset:  <https://example.ac.kr/kg/2026/dataset/> .",
        "@prefix dct:   <http://purl.org/dc/terms/> .",
        "@prefix prov:  <http://www.w3.org/ns/prov#> .",
        "@prefix xsd:   <http://www.w3.org/2001/XMLSchema#> .",
        "",
    ]
    for r in rows:
        def esc(s):
            return str(s).replace("\\", "\\\\").replace('"', '\\"')
        ttl.append(f'dset:{r["dataset_id"]} a kgo:Dataset ;')
        ttl.append(f'    dct:title "{esc(r["title"])}" ;')
        ttl.append(f'    dct:publisher "{esc(r["provider"])}" ;')
        if r["license"]:
            ttl.append(f'    dct:license "{esc(r["license"])}" ;')
        ttl.append(f'    dct:issued "{r["retrieved_at"]}"^^xsd:date .')
        ttl.append("")
    OUT_TTL.write_text("\n".join(ttl), encoding="utf-8")

    print("=" * 70)
    print(cat.to_string(index=False))
    print("=" * 70)
    print(text)
    print(f"\n저장: {OUT_CSV}\n      {OUT_TTL}\n      {REPORT}")


if __name__ == "__main__":
    main()
