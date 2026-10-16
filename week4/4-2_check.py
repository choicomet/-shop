# 실습 4-2 : 원본 확인 · 범위 조정 — 팀 데이터셋 16종 (2026-10-13 다시 정리)
# 저장소 루트(C:/github Work/#shop)에서 실행한다.
#   shop-data\.venv\Scripts\python.exe week4\4-2_check.py              # 전부
#   shop-data\.venv\Scripts\python.exe week4\4-2_check.py CS-01 ST-02  # 일부만
#
# 4-2 에서 하는 일 (교수님 설명 기준)
#   1) 인코딩 확인 : 원본을 제 인코딩으로 읽어 UTF-8 로 옮겼을 때 깨지는 글자가 없는지 센다
#   2) 범위 조정   : 우리가 쓸 범위가 원본보다 좁으면 그 범위만 남긴다 (이번에는 필요한 데이터셋이 없음 → 이유를 기록)
#   3) 문제 찾기   : 결측 · 중복 · 타입 · 표기 · 이상치 · 구조 문제를 컬럼마다 세어 '기록만' 한다
#   값을 고치거나 행을 지우거나 컬럼을 바꾸는 일은 하지 않는다 → 5장(정제·전처리)에서 한다
#
# 입력  data/raw/ · shop-data/raw/ · data/raw/team_received/ 의 원본 (읽기만 한다)
# 출력  data/check/<번호>_<ID>_columns.csv   컬럼별 점검표 (결측·고유값·공백·타입·범위)
#       data/check/check_summary.csv          데이터셋별 요약 (행 수 · 인코딩 · 중복 · 구조)
#       data/check/4-2_check_report.md        사람이 읽는 보고서 (노션에 옮길 내용)
#       data/check/utf8/                      CP949 원본을 UTF-8 로 옮긴 사본 (값은 그대로)

import csv
import io
import re
import sys
import json
import glob
import struct
import zipfile
import pathlib
import datetime
import collections

ROOT  = pathlib.Path(__file__).resolve().parents[1]
OUT   = ROOT / "data" / "check"
UTF8  = OUT / "utf8"
TODAY = datetime.date.today()

csv.field_size_limit(10 ** 8)
UNIQ_CAP = 200_000          # 고유값은 이 개수까지만 센다 (넘으면 'CAP+')

# 깨진 글자로 의심하는 모양 : 대체문자(�), UTF-8 을 CP949/Latin-1 로 잘못 읽었을 때 나오는 조합
BROKEN = re.compile(r"\ufffd|[ÃÂìëíêåäãâ][\x80-\xbf]|[\u00c0-\u00ff]{2,}")
DATE_PATTERNS = {
    "YYYY-MM-DD": re.compile(r"^\d{4}-\d{2}-\d{2}$"),
    "YYYYMMDD": re.compile(r"^\d{8}$"),
    "YYYY-MM-DD hh:mm:ss": re.compile(r"^\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}$"),
    "YYYYMM": re.compile(r"^\d{6}$"),
    "YYYYQ": re.compile(r"^\d{4}[1-4]$"),
    "YYYY": re.compile(r"^\d{4}$"),
}

# ── 데이터셋 설정 ───────────────────────────────────────────────
# no: 팀 카탈로그 번호, files: 저장소 루트 기준 glob, enc: 원본 인코딩
# key: 한 행을 가리키는 원본 컬럼(4-3 key_columns), codes: {컬럼: 기대 자릿수}, dates: 날짜 컬럼
# coord: (x컬럼, y컬럼, 좌표계), names: 이름 컬럼(표기 흔들림 확인), scope: 우리가 쓸 범위와 범위 조정 판단
DATASETS = [
    dict(no=1, notes=["상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임", "2015~2020년 일부 행은 상권 이름(CLS_NM)이 빈 값 — 분류ID 가 표마다 달라 이름 복원 불가"], id="CS-01", title="부동산원 소규모상가 임대료", files=["data/raw/rone_rent_raw.csv"], fmt="csv", enc="utf-8-sig",
         key=["STATBL_ID", "WRTTIME_IDTFR_ID", "CLS_ID", "ITM_ID"], codes={"WRTTIME_IDTFR_ID": 6}, dates=["WRTTIME_IDTFR_ID"],
         names=["CLS_NM"], numeric=["DTA_VAL"],
         scope="전국 상권·집계지역, 2015Q1~2026Q2 전체를 씀 → 범위 조정 없음"),
    dict(no=2, notes=["값 컬럼(DTA_VAL) 하나에 임대료(천원/㎡)와 효용비율(%)이 항목(ITM_NM)별로 섞임", "상권·집계 지역 행이 섞임", "1층 임대료가 CS-01 임대료와 같은 값"], id="CS-02", title="부동산원 층별 임대료·효용비율", files=["data/raw/rone_floor_raw.csv"], fmt="csv", enc="utf-8-sig",
         key=["STATBL_ID", "WRTTIME_IDTFR_ID", "GRP_ID", "CLS_ID", "ITM_ID"], codes={"WRTTIME_IDTFR_ID": 6},
         dates=["WRTTIME_IDTFR_ID"], names=["GRP_NM"], numeric=["DTA_VAL"],
         scope="전체 기간·지역을 씀 → 범위 조정 없음"),
    dict(no=3, notes=["상권 행과 집계 지역 행이 섞임"], id="CS-03", title="부동산원 공실률", files=["data/raw/rone_vacancy_raw.csv"], fmt="csv", enc="utf-8-sig",
         key=["STATBL_ID", "WRTTIME_IDTFR_ID", "CLS_ID", "ITM_ID"], codes={"WRTTIME_IDTFR_ID": 6}, dates=["WRTTIME_IDTFR_ID"],
         names=["CLS_NM"], numeric=["DTA_VAL"], scope="전체 기간·지역을 씀 → 범위 조정 없음"),
    dict(no=4, notes=["상권 행과 집계 지역 행이 섞임", "항목 이름 표기 섞임: 전환률 / 전환율"], id="CS-04", title="부동산원 전환율", files=["data/raw/rone_convrate_raw.csv"], fmt="csv", enc="utf-8-sig",
         key=["STATBL_ID", "WRTTIME_IDTFR_ID", "CLS_ID", "ITM_ID"], codes={"WRTTIME_IDTFR_ID": 6}, dates=["WRTTIME_IDTFR_ID"],
         names=["CLS_NM"], numeric=["DTA_VAL"], scope="전체 기간·지역을 씀 → 범위 조정 없음"),
    dict(no=5, notes=["거래 번호가 없어 한 행을 가리킬 기본키가 없음", "집합건물·일반건물 거래가 섞임", "지번이 마스킹(3**)되어 점포 단위 식별 불가"], id="CS-05", title="국토부 상업업무용 매매 실거래가", files=["data/raw/molit_nrg_trade_raw.csv"], fmt="csv",
         enc="utf-8-sig", key=[], codes={"sggCd": 5}, dates=[], names=["umdNm"],
         numeric=["dealAmount", "buildingAr", "plottageAr", "floor", "buildYear"],
         scope="전국 시군구 269 × 2006-01~2026-09 전체 수집 완료(2026-10-16) → 범위 조정 없음"),
    dict(no=6, multi=["buld_nm"], notes=["조사유형(buld_nm) 한 칸에 여러 값(쉼표)", "좌표계 EPSG:3857(웹 메르카토르) — 다른 데이터와 다름"], id="SP-01", title="부동산원 상권 구획도(SHP)", files=["data/raw/rone_trade_area_shp.zip"], fmt="dbf", enc="",
         key=["sec_seq"], codes={}, dates=["year"], names=["sec_nm"], numeric=[],
         scope="전국 상권 368개 전체를 씀 → 범위 조정 없음"),
    dict(no=7, notes=["동정보·호정보 컬럼이 전부 비어 있음"], id="ST-01", title="소진공 상가(상권)정보", files=["shop-data/raw/sbiz/소상공인시장진흥공단_상가(상권)정보_*_202606.csv"],
         fmt="csv", enc="utf-8-sig", key=["상가업소번호"],
         codes={"시도코드": 2, "시군구코드": 5, "행정동코드": 8, "법정동코드": 10, "상권업종소분류코드": 6},
         dates=[], coord=("경도", "위도", "WGS84"), names=["상호명"], numeric=["층정보"],
         scope="전국 16개 시도 파일 전체를 씀(서비스 범위 전국) → 범위 조정 없음"),
    dict(no=8, id="ST-02", title="상권업종 코드표", files=["shop-data/raw/sbiz/소상공인시장진흥공단_상가(상권)정보 업종코드_20230228.csv"],
         fmt="csv", enc="cp949", key=["소분류코드"], codes={"대분류코드": 2, "중분류코드": 4, "소분류코드": 6}, dates=[],
         names=["소분류명"], numeric=[], scope="코드표 전체 → 범위 조정 없음"),
    dict(no=9, notes=["영업 중 점포와 폐업 이력이 한 표에 섞임", "좌표계 EPSG:5174 — 다른 데이터(WGS84)와 다름"], id="ST-03", title="휴게음식점 인허가 — 전국 전체(폐업 포함, 최해성 수집)",
         files=["shop-data/raw/localdata/rest_cafes_전국_*.jsonl"], fmt="jsonl", enc="utf-8", key=["MNG_NO"],
         codes={"OPN_ATMY_GRP_CD": 7}, dates=["LCPMT_YMD", "CLSBIZ_YMD"], coord=("CRD_INFO_X", "CRD_INFO_Y", "EPSG:5174"),
         names=["BPLC_NM"], numeric=["LCTN_AREA"], status="SALS_STTS_NM",
         scope="전국 전체(영업+폐업)를 원본으로 둔다. 영업 중만 쓰는 것은 범위가 아니라 처리 기준이라 5장에서 정한다"),
    dict(no=9, notes=["좌표계 EPSG:5174", "휴게·일반음식점이 두 데이터로 나뉨"], id="ST-03s", title="휴게음식점 인허가 — 2026-06-30 영업 중 스냅샷(백승환, GitHub)",
         files=["data/raw/team_received/github_02dfa6a7/03_휴게음식점_인허가/휴게음식점_인허가_20260630.csv"], fmt="csv",
         enc="utf-8-sig", key=["관리번호"], codes={"개방자치단체코드": 7}, dates=["인허가일자", "폐업일자"],
         coord=("좌표정보X", "좌표정보Y", "EPSG:5174"), names=["사업장명"], numeric=["소재지면적"], status="영업상태명",
         scope="승환씨가 2026-06-30 기준 영업 중으로 걸러 받은 전국본 → 이미 범위가 정해져 있어 추가 조정 없음"),
    dict(no=10, notes=["좌표계 EPSG:5174", "관리번호 중복 행 있음(아래 기본키 겹침)"], id="ST-04", title="일반음식점 인허가 — 2026-06-30 영업 중 스냅샷(백승환, GitHub)",
         files=["data/raw/team_received/github_02dfa6a7/04_일반음식점_인허가/일반음식점_인허가_20260630.csv"], fmt="csv",
         enc="utf-8-sig", key=["관리번호"], codes={"개방자치단체코드": 7}, dates=["인허가일자", "폐업일자"],
         coord=("좌표정보X", "좌표정보Y", "EPSG:5174"), names=["사업장명"], numeric=["소재지면적"], status="영업상태명",
         scope="전국 영업 중 스냅샷 → 추가 조정 없음 (최해성 전국 전체 수집은 이 파일로 대신하고 멈춤)"),
    dict(no=11, notes=["개업율·폐업률은 비율 — 지역·업종을 합칠 때 더하면 안 됨"], id="ST-05", title="서울 상권분석서비스 점포-행정동", files=["shop-data/raw/seoul/서울시 상권분석서비스(점포-행정동)_*.csv"],
         fmt="csv", enc="cp949", key=["기준_년분기_코드", "행정동_코드", "서비스_업종_코드"], codes={"행정동_코드": 8, "기준_년분기_코드": 5},
         dates=["기준_년분기_코드"], names=["행정동_코드_명"], numeric=["전체_점포_수", "개업_율", "폐업_률"],
         scope="서울만 제공되는 자료 → 서울에서만 쓰고 '서울만 제공' 표기. 범위 조정 없음"),
    dict(no=12, id="DM-01", title="행정동 성별·연령별 주민등록 인구", files=["data/raw/demand_api/first_run/population/*/population_raw.csv"],
         fmt="csv", enc="utf-8-sig", key=["행정기관코드", "기준연월"], codes={"행정기관코드": 10}, dates=["기준연월"],
         names=["읍면동명"], numeric=["계", "남자", "여자"], scope="전국 56개월 전체 → 범위 조정 없음"),
    dict(no=13, notes=["all_corp_cnt·all_worker_cnt 는 시군구 합계가 모든 읍면동 행에 반복됨 — 한 표에 두 단위", "adm_cd 는 통계청 코드(행정동·법정동 코드와 다른 체계)"], id="DM-02", title="SGIS 사업체·종사자(읍면동)", files=["data/raw/demand_api/first_run/sgis/*/sgis_company_raw.csv"],
         fmt="csv", enc="utf-8-sig", key=["adm_cd"], codes={"adm_cd": 8}, dates=[], names=["adm_nm"],
         numeric=["corp_cnt", "tot_worker", "all_corp_cnt", "all_worker_cnt"], scope="전국 2024 → 범위 조정 없음"),
    dict(no=14, notes=["서울 자체 업종코드(63개) — 소상공인 업종코드와 다른 체계"], id="DM-03", title="서울 상권분석서비스 추정매출-행정동", files=["data/raw/demand_api/first_run/sales/seoul_sales_raw.csv"],
         fmt="csv", enc="utf-8-sig", key=["STDR_YYQU_CD", "ADSTRD_CD", "SVC_INDUTY_CD"], codes={"ADSTRD_CD": 8, "STDR_YYQU_CD": 5},
         dates=["STDR_YYQU_CD"], names=["ADSTRD_CD_NM"], numeric="AUTO", scope="서울만 제공 → 범위 조정 없음"),
    dict(no=15, notes=["예전 문서에 '생활인구'로 잘못 적힘 — 실제는 길단위인구"], id="DM-04", title="서울 상권분석서비스 길단위인구-행정동", files=["data/raw/demand_api/first_run/floating/seoul_floating_raw.csv"],
         fmt="csv", enc="utf-8-sig", key=["STDR_YYQU_CD", "ADSTRD_CD"], codes={"ADSTRD_CD": 8, "STDR_YYQU_CD": 5},
         dates=["STDR_YYQU_CD"], names=["ADSTRD_CD_NM"], numeric="AUTO", scope="서울만 제공 → 범위 조정 없음"),
    dict(no=16, notes=["역사_ID 는 노선별 번호 — 같은 역 이름에 ID 여러 개(예: 홍대입구 3개)"], id="DM-05", title="서울 역사마스터", files=["data/raw/demand_api/first_run/stations/seoul_stations_raw.csv"],
         fmt="csv", enc="utf-8-sig", key=["BLDN_ID"], codes={"BLDN_ID": 4}, dates=[], coord=("LOT", "LAT", "WGS84"),
         names=["BLDN_NM"], numeric=[], scope="수도권 역 전체(제공 범위) → 범위 조정 없음"),
]


# ── 읽기 ────────────────────────────────────────────────────────
def iter_rows(ds, stats):
    """(파일, 헤더, 행 dict) 를 차례로 돌려준다. 인코딩·구조 문제는 stats 에 센다."""
    files = sorted({p for pat in ds["files"] for p in glob.glob(str(ROOT / pat))})
    stats["files"] = [pathlib.Path(f).relative_to(ROOT).as_posix() for f in files]
    if not files:
        stats["error"] = "원본 파일 없음"
        return
    for f in files:
        if ds["fmt"] == "dbf":
            yield from iter_dbf(f, stats)
            continue
        raw = pathlib.Path(f).read_bytes()
        stats["bytes"] += len(raw)
        stats["bom"] = raw.startswith(b"\xef\xbb\xbf")
        try:
            text = raw.decode(ds["enc"])
        except UnicodeDecodeError as e:
            stats["decode_errors"] += 1
            stats["decode_error_example"] = str(e)[:120]
            text = raw.decode(ds["enc"], errors="replace")
        # UTF-8 로 옮겼다가 다시 읽어도 같은지 (원본이 CP949 인 파일)
        if ds["enc"].lower() not in ("utf-8", "utf-8-sig"):
            stats["utf8_roundtrip_ok"] = text.encode("utf-8").decode("utf-8") == text
            UTF8.mkdir(parents=True, exist_ok=True)
            (UTF8 / pathlib.Path(f).name).write_text(text, encoding="utf-8-sig")
            stats["utf8_copy"] = (UTF8 / pathlib.Path(f).name).relative_to(ROOT).as_posix()
        stats["broken_chars"] += len(BROKEN.findall(text))
        if ds["fmt"] == "jsonl":
            header = None
            for i, line in enumerate(text.splitlines()):
                if not line.strip():
                    stats["blank_lines"] += 1
                    continue
                it = json.loads(line)
                if header is None:
                    header = list(it)
                row = {k: ("" if v is None else str(v)) for k, v in it.items()}
                yield f, header, row
            continue
        reader = csv.reader(io.StringIO(text))
        header = next(reader)
        header = [h.lstrip("\ufeff") for h in header]
        stats.setdefault("headers", set()).add(tuple(header))
        for row in reader:
            if not row:
                stats["blank_lines"] += 1
                continue
            if len(row) != len(header):
                stats["width_mismatch"] += 1
                continue
            yield f, header, dict(zip(header, row))


def iter_dbf(f, stats):
    z = zipfile.ZipFile(f)
    names = z.namelist()
    dbf = z.read(next(n for n in names if n.lower().endswith(".dbf")))
    cpg = next((n for n in names if n.lower().endswith(".cpg")), None)
    enc = z.read(cpg).decode().strip() if cpg else "cp949"
    stats["bytes"] += len(dbf)
    n = struct.unpack("<I", dbf[4:8])[0]
    hl, rl = struct.unpack("<H", dbf[8:10])[0], struct.unpack("<H", dbf[10:12])[0]
    fields, pos = [], 32
    while dbf[pos] != 0x0D:
        fields.append((dbf[pos:pos + 11].split(b"\x00")[0].decode("latin-1"), dbf[pos + 16]))
        pos += 32
    header = [x for x, _ in fields]
    for i in range(n):
        r = dbf[hl + i * rl: hl + (i + 1) * rl]
        p, row = 1, {}
        for name, length in fields:
            try:
                v = r[p:p + length].decode(enc).strip()
            except UnicodeDecodeError:
                stats["decode_errors"] += 1
                v = r[p:p + length].decode(enc, errors="replace").strip()
            stats["broken_chars"] += len(BROKEN.findall(v))
            row[name] = v
            p += length
        yield f, header, row


# ── 점검 ────────────────────────────────────────────────────────
def to_float(v):
    try:
        return float(v.replace(",", ""))
    except ValueError:
        return None


def check(ds):
    st = collections.Counter()
    st.update(bytes=0, decode_errors=0, broken_chars=0, blank_lines=0, width_mismatch=0)
    stats = dict(st)
    stats["bom"] = None
    cols = {}
    full_rows, keys = set(), set()
    n = dup_full = dup_key = key_blank = 0
    coord = ds.get("coord")
    coord_bad = coord_blank = 0
    status = collections.Counter()
    for f, header, row in iter_rows(ds, stats):
        n += 1
        h = hash(tuple(row.get(c, "") for c in header))
        dup_full += h in full_rows
        full_rows.add(h)
        if ds["key"]:
            k = tuple(row.get(c, "") for c in ds["key"])
            key_blank += any(x.strip() == "" for x in k)
            dup_key += k in keys
            keys.add(k)
        if ds.get("status"):
            status[row.get(ds["status"], "")] += 1
        for c, v in row.items():
            p = cols.get(c)
            if p is None:
                p = cols[c] = dict(n=0, blank=0, space_edge=0, double_space=0, uniq=set(), uniq_cap=False,
                                   num_fail=0, negative=0, minv=None, maxv=None, lens=collections.Counter(),
                                   nondigit=0, date_fmt=collections.Counter(), date_bad=0, broken=0, multi=0, examples=[])
            p["n"] += 1
            if v.strip() == "":
                p["blank"] += 1
                continue
            if v != v.strip():
                p["space_edge"] += 1
            if "  " in v:
                p["double_space"] += 1
            if BROKEN.search(v):
                p["broken"] += 1
            if c in ds.get("multi", ()) and "," in v:
                p["multi"] += 1
            if not p["uniq_cap"]:
                p["uniq"].add(v)
                if len(p["uniq"]) > UNIQ_CAP:
                    p["uniq_cap"] = True
                    p["uniq"] = set()
            if len(p["examples"]) < 3 and v not in p["examples"]:
                p["examples"].append(v[:40])
            if c in ds["codes"]:
                p["lens"][len(v.strip())] += 1
                p["nondigit"] += not v.strip().isdigit()
            if c in ds["dates"]:
                fmt = next((k for k, rx in DATE_PATTERNS.items() if rx.match(v.strip())), "기타")
                p["date_fmt"][fmt] += 1
                y = v.strip()[:4]
                if not y.isdigit() or not (1900 <= int(y) <= TODAY.year):
                    p["date_bad"] += 1
            numeric = ds["numeric"]
            if numeric == "AUTO":
                numeric = [x for x in header if x.endswith("_CO") or x.endswith("_AMT")]
            if c in numeric:
                x = to_float(v)
                if x is None:
                    p["num_fail"] += 1
                else:
                    p["negative"] += x < 0
                    p["minv"] = x if p["minv"] is None else min(p["minv"], x)
                    p["maxv"] = x if p["maxv"] is None else max(p["maxv"], x)
        if coord:
            xv, yv = to_float(row.get(coord[0], "") or "x"), to_float(row.get(coord[1], "") or "x")
            if xv is None or yv is None:
                coord_blank += 1
            elif coord[2] == "WGS84" and not (124 <= xv <= 132 and 33 <= yv <= 39):
                coord_bad += 1
            elif coord[2] == "EPSG:5174" and not (0 < xv < 1_000_000 and -100_000 < yv < 1_000_000):
                coord_bad += 1
    stats.update(rows=n, dup_full=dup_full, dup_key=dup_key, key_blank=key_blank, coord_blank=coord_blank,
                 coord_bad=coord_bad, status=dict(status.most_common()))
    return stats, cols


def col_rows(ds, cols):
    out = []
    for c, p in cols.items():
        filled = p["n"] - p["blank"]
        out.append({
            "dataset_no": ds["no"], "dataset_id": ds["id"], "column": c, "rows": p["n"],
            "missing": p["blank"], "missing_pct": round(p["blank"] / p["n"] * 100, 2) if p["n"] else 0,
            "unique": "CAP+" if p["uniq_cap"] else len(p["uniq"]),
            "edge_space": p["space_edge"], "double_space": p["double_space"], "broken_chars": p["broken"],
            "code_len": ";".join(f"{k}자리:{v}" for k, v in sorted(p["lens"].items())) if p["lens"] else "",
            "code_nondigit": p["nondigit"] if c in ds["codes"] else "",
            "date_formats": ";".join(f"{k}:{v}" for k, v in p["date_fmt"].most_common()) if p["date_fmt"] else "",
            "date_out_of_range": p["date_bad"] if c in ds["dates"] else "",
            "num_fail": p["num_fail"] if p["minv"] is not None or p["num_fail"] else "",
            "negative": p["negative"] if p["minv"] is not None else "",
            "min": p["minv"] if p["minv"] is not None else "", "max": p["maxv"] if p["maxv"] is not None else "",
            "multi_value_cells": p["multi"] if c in ds.get("multi", ()) else "",
            "filled": filled, "examples": " | ".join(p["examples"]),
        })
    return out


def main():
    want = set(sys.argv[1:])
    OUT.mkdir(parents=True, exist_ok=True)
    summary, md = [], []
    for ds in DATASETS:
        if want and ds["id"] not in want:
            continue
        t0 = datetime.datetime.now()
        stats, cols = check(ds)
        rows = col_rows(ds, cols)
        path = OUT / f"{ds['no']:02d}_{ds['id']}_columns.csv"
        with open(path, "w", encoding="utf-8-sig", newline="") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]) if rows else ["column"])
            w.writeheader()
            w.writerows(rows)
        issues = []
        if stats["decode_errors"]:
            issues.append(f"인코딩 오류 {stats['decode_errors']}")
        if stats["broken_chars"]:
            issues.append(f"깨진 글자 의심 {stats['broken_chars']}")
        if stats["width_mismatch"]:
            issues.append(f"컬럼 수가 다른 행 {stats['width_mismatch']}")
        if len(stats.get("headers", ())) > 1:
            issues.append(f"파일마다 헤더 순서 다름 {len(stats['headers'])}종")
        if stats["dup_full"]:
            issues.append(f"완전히 같은 행 {stats['dup_full']:,}")
        if ds["key"] and stats["dup_key"]:
            issues.append(f"기본키({';'.join(ds['key'])}) 겹침 {stats['dup_key']:,}")
        if ds["key"] and stats["key_blank"]:
            issues.append(f"기본키 빈 값 {stats['key_blank']:,}")
        if ds.get("coord"):
            issues.append(f"좌표 없음 {stats['coord_blank']:,} · 범위 밖 {stats['coord_bad']:,} ({ds['coord'][2]})")
        for r in rows:
            if r["missing_pct"] == 100:
                issues.append(f"{r['column']} 전부 빈 값")
            if r["negative"]:
                issues.append(f"{r['column']} 음수 {r['negative']}")
            if r["num_fail"]:
                issues.append(f"{r['column']} 숫자 아님 {r['num_fail']}")
            if r["date_out_of_range"]:
                issues.append(f"{r['column']} 날짜 범위 밖 {r['date_out_of_range']}")
            if r["code_len"] and ";" in r["code_len"]:
                issues.append(f"{r['column']} 자릿수 섞임({r['code_len']})")
            if r["edge_space"]:
                issues.append(f"{r['column']} 앞뒤 공백 {r['edge_space']:,}")
            if r["multi_value_cells"]:
                issues.append(f"{r['column']} 한 칸에 여러 값 {r['multi_value_cells']:,}")
        part = sorted((r for r in rows if 0 < r["missing_pct"] < 100), key=lambda r: -r["missing_pct"])
        if part:
            issues.append("결측 있는 컬럼 " + ", ".join(f"{r['column']} {r['missing_pct']}%" for r in part[:8])
                          + (f" 외 {len(part) - 8}개" if len(part) > 8 else ""))
        issues += [f"[점검 메모] {x}" for x in ds.get("notes", [])]
        summary.append({
            "dataset_no": ds["no"], "dataset_id": ds["id"], "title": ds["title"], "files": len(stats.get("files", [])),
            "encoding": ds["enc"] or "dbf(.cpg)", "bom": stats["bom"], "rows": stats["rows"], "columns": len(cols),
            "decode_errors": stats["decode_errors"], "broken_chars": stats["broken_chars"],
            "utf8_copy": stats.get("utf8_copy", ""), "width_mismatch": stats["width_mismatch"],
            "dup_full_rows": stats["dup_full"], "dup_key_rows": stats["dup_key"] if ds["key"] else "",
            "status": json.dumps(stats["status"], ensure_ascii=False) if stats["status"] else "",
            "scope_decision": ds["scope"], "issues": " / ".join(issues),
        })
        md += [f"### {ds['no']}. {ds['id']} {ds['title']}",
               f"- 파일 {len(stats.get('files', []))}개 · 인코딩 {ds['enc'] or 'dbf(.cpg)'} · {stats['rows']:,}행 · 컬럼 {len(cols)}개",
               f"- 인코딩 확인 : 디코딩 오류 {stats['decode_errors']} · 깨진 글자 의심 {stats['broken_chars']}"
               + (f" · UTF-8 사본 {stats.get('utf8_copy')}" if stats.get("utf8_copy") else ""),
               f"- 범위 조정 : {ds['scope']}",
               "- 발견한 문제 : " + (" / ".join(issues) if issues else "없음"), ""]
        print(f"[{ds['id']}] {stats['rows']:,}행 · {len(cols)}컬럼 · 문제 {len(issues)}건 ({(datetime.datetime.now() - t0).seconds}초)")

    allpath = OUT / "check_summary.csv"
    old = []
    if want and allpath.exists():
        with open(allpath, encoding="utf-8-sig", newline="") as f:
            old = [r for r in csv.DictReader(f) if r["dataset_id"] not in want]
    merged = sorted(old + summary, key=lambda r: (int(r["dataset_no"]), r["dataset_id"]))
    with open(allpath, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(summary[0]))
        w.writeheader()
        w.writerows(merged)
    head = ["# 4-2 원본 확인 · 범위 조정 보고서", f"- 실행 {datetime.datetime.now():%Y-%m-%d %H:%M}",
            "- 원본은 읽기만 했다. 값·행·컬럼을 바꾸지 않았다(고치는 일은 5장).", ""]
    (OUT / ("4-2_check_report.md" if not want else "4-2_check_report_partial.md")).write_text(
        "\n".join(head + md), encoding="utf-8")
    print(f"저장: {allpath}")


if __name__ == "__main__":
    main()
