# 실습 4-3 (팀) : 팀내 데이터셋 통합 카탈로그 — 비용·공간 · 경쟁 · 수요 데이터를 한 카탈로그로
# 저장소 루트(C:\github Work\#shop)에서 실행한다.
#   python week4/4-3_build_team_catalog.py
#
# 데이터를 합치는 게 아니라, 팀이 쓰는 데이터셋을 한 표(고정 11컬럼)에 모으고
# 서로 어떤 연결키(K1~K5)로 이어지는지 정리한다.
# [2026-10-13] 4-3 은 원본 기준 카탈로그다 (정제 후 행 수로 갱신한 카탈로그는 5장 week5/5-3_report.py → data/datasets_clean.csv).
#   일반음식점(ST-04)은 백승환 GitHub 전국 파일(2026-06-30 영업 중)로 바꿨다 (최해성 전국 수집은 멈춤).
#
# 입력  data/datasets.csv                 최해성 카탈로그 (4-3_build_catalog.py 가 만든 것, 그대로 가져온다)
#       shop-data/raw/ · data/raw/ 의 파일 경쟁 · 수요 데이터 — 원본 행 수를 실제로 센다 (읽기만 한다)
# 출력  data/datasets_team.csv            팀 통합 카탈로그 (11컬럼, 순서 MASTER_SPEC §5.2, dataset_id 는 번호만)
#       data/datasets_team.ttl            메타데이터 트리플
#       data/_team_catalog_report.txt     승인 기준 점검 + 연결키 표
#
# K1 행정구역코드 · K2 좌표 · K3 도로명주소 · K4 시간 · K5 분류코드
# license · portal_url 은 각 상세 페이지를 열어 확인한 값이다 (2026-10-08 확인).
# key_columns · linking_keys 는 실제 파일 헤더 / API 1건 응답에 있는 필드명으로 정했다.

import csv
import sys
import glob
import pathlib
import datetime

import pandas as pd

ROOT     = pathlib.Path(__file__).resolve().parents[1]
MINE_CSV = ROOT / "data" / "datasets.csv"
SHOP_RAW = ROOT / "shop-data" / "raw"
OUT_CSV  = ROOT / "data" / "datasets_team.csv"
OUT_TTL  = ROOT / "data" / "datasets_team.ttl"
REPORT   = ROOT / "data" / "_team_catalog_report.txt"

COLS = ["dataset_id", "title", "provider", "portal_url", "api_or_file", "license",
        "retrieved_at", "row_count", "key_columns", "linking_keys", "notes"]

# 최해성 데이터셋은 data/datasets.csv 에서 그대로 가져오고, 담당자만 notes 앞에 붙인다
MINE_OWNER = "최해성"
# 수요 데이터는 원래 조준영 담당이었으나 최해성이 대신 수집했다. 표기: 원래 담당 (최해성) (준영이 일부 수집한 ST-07 은 12번으로 56개월 전체를 추가 수집, ST-06 은 같은 원천 전국 파일 ST-01 로 전체 수집)
DEMAND_OWNER = "조준영 (최해성)"

# 팀원 데이터셋. rows 는 이 노트북에 파일이 있으면 실제로 세는 방법, 없으면 None
TEAM = [
    {
        "dataset_id": "ST-01", "owner": "백승환",
        "title": "소상공인시장진흥공단_상가(상권)정보_20260630",
        "provider": "소상공인시장진흥공단",
        "portal_url": "https://www.data.go.kr/data/15083033/fileData.do",
        "api_or_file": "file", "license": "이용허락범위 제한 없음",
        "rows": ("csv_glob", "sbiz/소상공인시장진흥공단_상가(상권)정보_*_202606.csv", "utf-8-sig"),
        "key_columns": "상가업소번호",
        "linking_keys": "K1;K2;K3;K5",
        "notes": "인코딩 UTF-8(BOM). 전국 16개 시도 CSV(ZIP 안). K1=행정동코드(8자리)·법정동코드(10자리)·시군구코드(5자리, CS-05 sggCd 와 같은 체계), "
                 "K2=경도·위도(WGS84), K3=도로명주소, K5=상권업종 대·중·소분류코드. 기준 2026-06-30(행 단위 시간 없음)",
    },
    {
        "dataset_id": "ST-02", "owner": "백승환",
        "title": "소상공인시장진흥공단_상가(상권)정보 업종코드_20230228",
        "provider": "소상공인시장진흥공단",
        "portal_url": "https://www.data.go.kr/data/15067631/fileData.do",
        "api_or_file": "file", "license": "이용허락범위 제한 없음",
        "rows": ("csv_glob", "sbiz/소상공인시장진흥공단_상가(상권)정보 업종코드_20230228.csv", "cp949"),
        "key_columns": "소분류코드",
        "linking_keys": "K5",
        "notes": "인코딩 CP949. 대분류·중분류·소분류 코드표. ST-01 의 상권업종코드와 같은 체계(코드로 조인)",
    },
    {
        "dataset_id": "ST-03", "owner": "백승환 (최해성)",  # 전국 재수집: 최해성
        "title": "행정안전부_식품_휴게음식점 조회서비스",
        "provider": "행정안전부",
        "portal_url": "https://www.data.go.kr/data/15154921/openapi.do",
        "api_or_file": "api", "license": "이용허락범위 제한 없음",
        "rows": ("jsonl_glob", "localdata/rest_cafes_전국_*.jsonl", "utf-8"),
        "key_columns": "MNG_NO",
        "linking_keys": "K1;K2;K3;K4",
        "notes": "인코딩 UTF-8(JSONL). 전국 수집분(2026-10-13, totalCount 649,708건과 일치, 관리번호 중복 0, 영업 199,210 · 폐업 450,498). K1=OPN_ATMY_GRP_CD(개방자치단체코드), K2=CRD_INFO_X·Y(EPSG:5174), "
                 "K3=ROAD_NM_ADDR, K4=LCPMT_YMD(인허가일자)·CLSBIZ_YMD(폐업일자). "
                 "2026-06-30 기준 영업 중 스냅샷(백승환 GitHub, 182,783행)도 원본으로 함께 보관",
    },
    {
        "dataset_id": "ST-04", "owner": "백승환",
        "title": "행정안전부_식품_일반음식점 조회서비스",
        "provider": "행정안전부",
        "portal_url": "https://www.data.go.kr/data/15154916/openapi.do",
        "api_or_file": "api", "license": "이용허락범위 제한 없음",
        "rows": ("csv_root", "data/raw/team_received/github_02dfa6a7/04_일반음식점_인허가/일반음식점_인허가_20260630.csv", "utf-8-sig"),
        "retrieved": "2026-10-07",   # GitHub 압축(shop_데이터셋_날짜통합ver.zip) 안 파일 날짜 — 압축을 다시 푼 날이 아님
        "key_columns": "관리번호",
        "linking_keys": "K1;K2;K3;K4",
        "notes": "인코딩 UTF-8(BOM). 백승환 GitHub(datasets 브랜치 shop_데이터셋_날짜통합ver) 전국 파일 — 2026-06-30 기준 영업 중만 받은 스냅샷(폐업 이력 없음). "
                 "컬럼은 같은 API 의 한글 이름(관리번호·좌표정보X·Y 등). 관리번호 중복 988행(4-2 점검)",
    },
    {
        "dataset_id": "ST-05", "owner": "백승환",
        "title": "서울시 상권분석서비스(점포-행정동)",
        "provider": "서울특별시(서울신용보증재단)",
        "portal_url": "https://data.seoul.go.kr/dataList/OA-22172/S/1/datasetView.do",
        "api_or_file": "file", "license": "공공누리 1유형: 출처표시 (상업적 이용 및 변경 가능)",
        "rows": ("csv_glob", "seoul/서울시 상권분석서비스(점포-행정동)_*.csv", "cp949"),
        "key_columns": "기준_년분기_코드;행정동_코드;서비스_업종_코드",
        "linking_keys": "K1;K4;K5",
        "notes": "인코딩 CP949. 개업·폐업·프랜차이즈 점포 수. K1=행정동_코드(8자리, ST-01 행정동코드와 같은 체계), K4=기준_년분기_코드, "
                 "K5=서비스_업종_코드(서울 자체 분류, 상권업종코드와 다름)",
    },
]


# 지금 카탈로그는 현재 수집분 기준이다. 아래는 나중에 따로 재수집해서 채운다.
RECOLLECT = [
    "백승환(경쟁): 일반음식점 인허가(ST-04) — GitHub 전국 영업 중 스냅샷 사용 (폐업 이력이 필요하면 다시 받아야 함)",
    "최해성(비용·공간): 행정동 경계 — 카탈로그 미등록 / 법정동 경계 — 신청 승인 대기",
    "조준영 (최해성)(수요): SGIS(DM-02) 이용조건 확인 필요",
]


# 수요 데이터 5종 — data/raw/demand_api/first_run/ 의 원본 (2026-10-12 수집, 원본 기준 행 수)
DEMAND = [
    {
        "dataset_id": "DM-01", "title": "행정안전부 지역별(행정동) 성별 연령별 주민등록 인구", "provider": "행정안전부",
        "portal_url": "https://www.data.go.kr/data/15097972/fileData.do", "api_or_file": "api",
        "license": "이용허락범위 제한 없음", "retrieved": "2026-10-12",
        "rows": ("csv_root", "data/raw/demand_api/first_run/population/*/population_raw.csv", "utf-8-sig"),
        "key_columns": "행정기관코드;기준연월", "linking_keys": "K1;K4",
        "notes": "인코딩 UTF-8(BOM). 전국 56개월(2022-02~2026-09) 월별 파일 56개. 행정기관코드 10자리(앞 8자리 = 행정동코드). "
                 "월마다 나이 컬럼 표기·순서가 다름(만0세남자 / 0세남자)",
    },
    {
        "dataset_id": "DM-02", "title": "SGIS 전국사업체조사 사업체·종사자(읍면동)", "provider": "국가데이터처 SGIS",
        "portal_url": "https://link.mods.go.kr/developer/html/openApi/api/data.html", "api_or_file": "api",
        "license": "확인 필요: SGIS 저작권 정책은 KOGL 표시 여부 확인을 요구함; 본 API별 표시 미확인", "retrieved": "2026-10-12",
        "rows": ("csv_root", "data/raw/demand_api/first_run/sgis/*/sgis_company_raw.csv", "utf-8-sig"),
        "key_columns": "adm_cd", "linking_keys": "K1;K4",
        "notes": "인코딩 UTF-8(BOM). 2024년 읍면동(기준 연도는 원본 컬럼이 아니라 요청 연도·폴더 2024). adm_cd 는 통계청(SGIS) 코드라 행안부 코드와 직접 조인 금지. "
                 "all_corp_cnt·all_worker_cnt 는 시군구 합계가 모든 읍면동 행에 반복",
    },
    {
        "dataset_id": "DM-03", "title": "서울시 상권분석서비스 추정매출-행정동", "provider": "서울특별시·서울신용보증재단",
        "portal_url": "https://data.seoul.go.kr/dataList/OA-22175/A/1/datasetView.do", "api_or_file": "api",
        "license": "공공누리 제1유형: 출처표시", "retrieved": "2026-10-12",
        "rows": ("csv_root", "data/raw/demand_api/first_run/sales/seoul_sales_raw.csv", "utf-8-sig"),
        "key_columns": "ADSTRD_CD;STDR_YYQU_CD;SVC_INDUTY_CD", "linking_keys": "K1;K4;K5",
        "notes": "인코딩 UTF-8(BOM). 서울만 제공. 2021Q1~2026Q2 행정동×분기×업종, 매출액 원·건수 건(추정치). "
                 "SVC_INDUTY_CD 는 서울 업종코드(63개)라 소진공 코드와 직접 조인 금지. 음수 -1 두 칸 있음",
    },
    {
        "dataset_id": "DM-04", "title": "서울시 상권분석서비스 길단위인구-행정동", "provider": "서울특별시·서울신용보증재단",
        "portal_url": "https://data.seoul.go.kr/dataList/OA-22178/A/1/datasetView.do", "api_or_file": "api",
        "license": "공공누리 제1유형: 출처표시", "retrieved": "2026-10-12",
        "rows": ("csv_root", "data/raw/demand_api/first_run/floating/seoul_floating_raw.csv", "utf-8-sig"),
        "key_columns": "ADSTRD_CD;STDR_YYQU_CD", "linking_keys": "K1;K4",
        "notes": "인코딩 UTF-8(BOM). 서울만 제공. 2021Q1~2026Q2 행정동×분기 길단위인구(주민등록 인구와 다른 모집단)",
    },
    {
        "dataset_id": "DM-05", "title": "서울시 역사마스터 정보", "provider": "서울특별시",
        "portal_url": "https://data.seoul.go.kr/dataList/OA-21232/A/1/datasetView.do", "api_or_file": "api",
        "license": "공공누리 제1유형: 출처표시", "retrieved": "2026-10-12",
        "rows": ("csv_root", "data/raw/demand_api/first_run/stations/seoul_stations_raw.csv", "utf-8-sig"),
        "key_columns": "BLDN_ID;ROUTE", "linking_keys": "K2",
        "notes": "인코딩 UTF-8(BOM). 수도권 역. 역 ID 는 노선별 번호(같은 역 이름에 ID 여러 개), 앞자리 0 보존. 좌표 LAT·LOT(WGS84)",
    },
]
for d in DEMAND:
    d["owner"] = DEMAND_OWNER


def count_rows(spec):
    """이 노트북에 있는 원본 파일의 행 수를 센다 (읽기만 한다)."""
    if spec is None:
        return "", []
    kind, pattern, enc = spec
    base = ROOT if kind == "csv_root" else SHOP_RAW
    files = sorted(glob.glob(str(base / pattern)))
    if not files:
        return "", []
    n = 0
    for f in files:
        with open(f, encoding=enc, errors="replace", newline="") as fh:
            if kind in ("csv_glob", "csv_root"):
                n += sum(1 for _ in csv.reader(fh)) - 1      # 헤더 제외
            else:
                n += sum(1 for line in fh if line.strip())
    return n, files


def main():
    if not MINE_CSV.exists():
        sys.exit(f"{MINE_CSV} 가 없습니다. 먼저 week4/4-3_build_catalog.py 를 실행해 주세요.")
    mine = pd.read_csv(MINE_CSV, dtype=str, encoding="utf-8-sig").fillna("")
    mine["notes"] = f"담당 {MINE_OWNER}. " + mine["notes"]
    # CS-05 는 승환도 같은 API 를 받았다 (같은 데이터셋이라 한 줄로 둔다)
    mine.loc[mine["dataset_id"] == "CS-05", "notes"] = (
        mine.loc[mine["dataset_id"] == "CS-05", "notes"] + " / 승환도 같은 API 수집(종로구 2015-12 1건 확인)")

    rows = []
    today = datetime.date.today().isoformat()
    for t in TEAM + DEMAND:
        n, files = count_rows(t["rows"])
        print(f"[{t['dataset_id']}] {t['title']}  행 수 {n if n != '' else '(파일 없음)'}  파일 {len(files)}개")
        rows.append({
            "dataset_id": t["dataset_id"], "title": t["title"], "provider": t["provider"],
            "portal_url": t["portal_url"], "api_or_file": t["api_or_file"], "license": t["license"],
            "retrieved_at": t.get("retrieved") or max(datetime.date.fromtimestamp(pathlib.Path(f).stat().st_mtime) for f in files).isoformat()
                            if files else "",   # 원본 파일을 받은(저장한) 날짜 — 실행 날짜가 아님
            "row_count": n, "key_columns": t["key_columns"],
            "linking_keys": t["linking_keys"], "notes": f"담당 {t['owner']}. " + t["notes"],
        })

    parts = [mine[COLS], pd.DataFrame(rows)[COLS]]
    cat = pd.concat(parts, ignore_index=True)
    # 기본키(dataset_id)는 번호만 쓴다 (교수님 피드백: '이름+번호' 형식 PK 지양).
    # 예전 코드형 ID(CS-01, ST-01, DM-01 …)는 notes 맨 앞에 '이전 ID' 로 남긴다.
    cat["notes"] = "이전 ID " + cat["dataset_id"] + ". " + cat["notes"]
    old_ids = cat["dataset_id"].tolist()
    cat["dataset_id"] = [str(i) for i in range(1, len(cat) + 1)]
    id_map = dict(zip(old_ids, cat["dataset_id"]))
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    cat.to_csv(OUT_CSV, index=False, encoding="utf-8-sig")

    # ── 승인 기준 점검 + 연결키 표 ─────────────────────────────
    keys = ["K1", "K2", "K3", "K4", "K5"]
    has = {k: cat.loc[cat["linking_keys"].str.contains(k), "dataset_id"].tolist() for k in keys}
    label = {v: f"{v}({k})" for k, v in id_map.items()}     # 보고서에는 '새 번호(이전 ID)' 로 표시
    passed = (len(cat) >= 3 and (cat["linking_keys"] != "").all()
              and any(len(v) >= 2 for v in has.values()) and len(has["K4"]) >= 1)
    lines = [
        f"데이터셋 {len(cat)}종 / 기관 {cat['provider'].nunique()}곳 / 비용·공간 · 경쟁 · 수요",
        f"linking_keys 빈 행: {int((cat['linking_keys'] == '').sum())}",
        f"판정: {'통과' if passed else '보완 필요'}",
        "",
        "연결키별 데이터셋",
        *[f"  {k} ({len(v)}종): {', '.join(label[x] for x in v)}" for k, v in has.items()],
        "",
        "연결할 때 주의 (코드 체계·해상도가 서로 다름)",
        "  K1 : 시군구 5자리(CS-05 sggCd = ST-01 시군구코드) · 행정동 8자리(ST-01·ST-05·DM-03·DM-04) = DM-01 행정기관코드 10자리의 앞 8자리",
        "       · SGIS 8자리(DM-02)는 통계청 체계 → 대응표로 변환 · 개방자치단체코드 7자리(ST-03·04)는 다른 체계 → 좌표(K2)나 주소(K3)로 연결",
        "  K2 : WGS84 경위도(ST-01, DM-05) · EPSG:5174(ST-03·04) · EPSG:3857(SP-01) → 좌표계 변환 후 공간조인",
        "  K4 : 분기(CS-01~04, ST-05, DM-03·04) · 월(CS-05, DM-01) · 연(DM-02) · 일자(ST-03·04) → 행정동 × 분기로 맞춘다",
        "  K5 : 상권업종코드(ST-01·02) · 서울 서비스업종(ST-05 100개, DM-03 63개)은 서로 다른 체계 → 업종 대응표 필요",
        "  CS-01~04 의 지역은 상권 이름 → SP-01 상권 구획도(sec_nm)로 공간화한 뒤 K2 로 연결",
        "  ST-05 · DM-03 · DM-04 는 서울만, DM-05 는 수도권만 제공 → 사용 시 '서울만 제공' 표기",
        "",
        "위 설명의 CS·ST·DM 기호는 이전 ID 다 (번호 대응은 연결키별 목록 참고)",
        "",
        "license 빈 데이터셋   : " + (", ".join(cat.loc[cat["license"] == "", "dataset_id"]) or "없음"),
        "portal_url 빈 데이터셋: " + (", ".join(cat.loc[cat["portal_url"] == "", "dataset_id"]) or "없음"),
        "row_count 빈 데이터셋 : " + (", ".join(cat.loc[cat["row_count"].astype(str) == "", "dataset_id"]) or "없음"),
        "",
        "남은 것 — 재수집·확인 예정",
        *[f"  {x}" for x in RECOLLECT],
    ]
    text = "\n".join(lines)
    REPORT.write_text(text, encoding="utf-8")

    # ── 메타데이터 트리플 ───────────────────────────────────────
    def esc(s):
        return str(s).replace("\\", "\\\\").replace('"', '\\"')
    ttl = [
        "@prefix kgo:   <https://example.ac.kr/kg/2026/ontology#> .",
        "@prefix dset:  <https://example.ac.kr/kg/2026/dataset/> .",
        "@prefix dct:   <http://purl.org/dc/terms/> .",
        "@prefix prov:  <http://www.w3.org/ns/prov#> .",
        "@prefix xsd:   <http://www.w3.org/2001/XMLSchema#> .",
        "",
    ]
    for _, r in cat.iterrows():
        ttl += [
            f'dset:{r["dataset_id"]} a kgo:Dataset ;',
            f'    dct:title "{esc(r["title"])}" ;',
            f'    dct:publisher "{esc(r["provider"])}" ;',
            f'    dct:license "{esc(r["license"])}" ;',
            f'    dct:source "{esc(r["portal_url"])}" ;',
            f'    dct:issued "{r["retrieved_at"]}"^^xsd:date .',
            "",
        ]
    OUT_TTL.write_text("\n".join(ttl), encoding="utf-8")

    print("=" * 70)
    print(cat[["dataset_id", "provider", "api_or_file", "row_count", "linking_keys"]].to_string(index=False))
    print("=" * 70)
    print(text)
    print(f"\n저장: {OUT_CSV}\n      {OUT_TTL}\n      {REPORT}")


if __name__ == "__main__":
    main()
