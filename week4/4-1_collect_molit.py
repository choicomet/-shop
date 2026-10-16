# 실습 4-1 : OpenAPI 수집 — CS-05 국토교통부 상업업무용 부동산 매매 실거래가
# 저장소 루트(C:\github Work\#shop)에서 실행한다.
#   python week4/4-1_collect_molit.py
#
# 범위 : 제공되는 전체 — 전국 시군구 전부 × 2006년 1월 ~ 지난달
#   · 지역 목록은 행정표준코드관리시스템 '법정동코드 전체자료'에서 현재 존재하는 시군구 코드를 쓴다
#     (과거 거래도 현재 코드로 조회된다. 폐지 코드로는 0건이 나온다)
#   · 호출 수가 약 6만 7천 번이라 하루 트래픽 한도에 걸린다.
#     → 받은 응답은 XML 로 저장해 두고, 다시 실행하면 저장된 것은 건너뛰고 이어서 받는다.
#       한도에 걸리거나 Ctrl+C 로 멈추면, 그때까지 받은 것으로 CSV 를 만든다. 다음 날 다시 실행하면 된다.
#   · API 를 부르지 않고 저장된 XML 로 CSV 만 다시 만들 때:
#       python week4/4-1_collect_molit.py --offline
#
# 하는 일
#   [1] 서비스키를 shop-data/.env 에서만 읽는다 (코드에 키를 적지 않는다)
#   [2] numOfRows=1 로 한 건만 받아 실제 필드명을 눈으로 확인한다
#   [3] totalCount 로 페이지 수를 계산해 전체를 받는다
#   [4] 응답 XML 원본을 그대로 보관한다
#   [5] API 필드명·값을 바꾸지 않은 raw CSV 를 data/raw/ 에 저장한다 (공백도 자르지 않는다)
#
# 결과
#   data/ref/bjd_code_full.zip                             (법정동코드 전체자료 원본)
#   data/raw/molit_nrg/api_response/{지역코드}_{계약년월}_p{페이지}.xml
#   data/raw/molit_nrg_trade_raw.csv
#   data/raw/molit_nrg/_collect_log.csv      (요청별 totalCount·행수·수집시각)

import os
import csv
import sys
import time
import zipfile
import pathlib
import datetime
import xml.etree.ElementTree as ET

import requests

# ────────────────────────────────────────────────────────────────
# [0] 설정
# ────────────────────────────────────────────────────────────────
ENDPOINT = "https://apis.data.go.kr/1613000/RTMSDataSvcNrgTrade/getRTMSDataSvcNrgTrade"

# 법정동코드 전체자료 (행정표준코드관리시스템 code.go.kr)
BJD_URL  = "https://www.code.go.kr/etc/codeFullDown.do"
BJD_FORM = {"codeseId": "00002"}

START_YM = "200601"   # 이 API 가 제공하는 첫 계약년월
_today   = datetime.date.today()
_last    = _today.replace(day=1) - datetime.timedelta(days=1)
END_YM   = f"{_last.year}{_last.month:02d}"   # 지난달까지 (이 달 포함)

NUM_OF_ROWS = 1000    # 한 페이지에 받을 건수
SLEEP_SEC   = 0.3     # 호출 사이 대기
TIMEOUT     = 30

# 하루 트래픽 한도 초과 등 '오늘은 더 받을 수 없음'을 뜻하는 결과코드
STOP_CODES = {"22", "022"}

ROOT     = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR  = ROOT / "data" / "raw"
BJD_ZIP  = ROOT / "data" / "ref" / "bjd_code_full.zip"
XML_DIR  = RAW_DIR / "molit_nrg" / "api_response"
OUT_CSV  = RAW_DIR / "molit_nrg_trade_raw.csv"
LOG_CSV  = RAW_DIR / "molit_nrg" / "_collect_log.csv"


# True 이면 API 를 부르지 않고 저장된 XML 만 쓴다 (--offline, 또는 한도·Ctrl+C 로 멈춘 뒤)
OFFLINE = "--offline" in sys.argv[1:]


class StopToday(Exception):
    """트래픽 한도 등으로 오늘 수집을 멈춰야 할 때."""


def load_service_key() -> str:
    """서비스키는 .env 에서만 읽는다. 코드·로그·결과 파일에 키를 남기지 않는다."""
    key = os.environ.get("DATA_GO_KR_SERVICE_KEY")
    if key:
        return key.strip()
    env_path = ROOT / "shop-data" / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "DATA_GO_KR_SERVICE_KEY":
                return value.strip().strip('"').strip("'")
    sys.exit(
        "shop-data/.env 에 DATA_GO_KR_SERVICE_KEY 가 없습니다.\n"
        "  shop-data/.env 파일에  DATA_GO_KR_SERVICE_KEY=발급받은_디코딩_키  형태로 넣어 주세요."
    )


def load_sgg_codes() -> dict:
    """법정동코드 전체자료에서 현재 존재하는 시군구(앞 5자리) 코드를 모두 읽는다."""
    if not BJD_ZIP.exists():
        print(f"법정동코드 전체자료 받기 → {BJD_ZIP}")
        res = requests.post(BJD_URL, data=BJD_FORM, timeout=TIMEOUT)
        res.raise_for_status()
        BJD_ZIP.parent.mkdir(parents=True, exist_ok=True)
        BJD_ZIP.write_bytes(res.content)
    with zipfile.ZipFile(BJD_ZIP) as z:
        text = z.read(z.infolist()[0]).decode("cp949")
    codes = {}
    for line in text.splitlines()[1:]:
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        code, name, status = parts[0], parts[1], parts[2].strip()
        # 시군구 단위(뒤 5자리 00000, 시도 자체 제외) 이면서 폐지되지 않은 코드
        if status == "존재" and code[5:] == "00000" and code[2:5] != "000":
            codes[code[:5]] = name
    if not codes:
        sys.exit(f"시군구 코드를 읽지 못했습니다: {BJD_ZIP}")
    return codes


def month_range(start_ym: str, end_ym: str):
    """'200601' ~ '202609' 를 월 단위로 펼친다."""
    y, m = int(start_ym[:4]), int(start_ym[4:])
    ey, em = int(end_ym[:4]), int(end_ym[4:])
    while (y, m) <= (ey, em):
        yield f"{y}{m:02d}"
        m += 1
        if m == 13:
            y, m = y + 1, 1


def parse(text: str):
    """응답 문자열 → (resultCode, resultMsg, totalCount, item목록)."""
    root = ET.fromstring(text)
    result_code = (root.findtext(".//resultCode") or "").strip()
    result_msg  = (root.findtext(".//resultMsg") or "").strip()
    total_text  = (root.findtext(".//totalCount") or "0").strip()
    total_count = int(total_text) if total_text.isdigit() else 0
    items = root.findall(".//item")
    return result_code, result_msg, total_count, items


def call_api(service_key: str, sgg_cd: str, deal_ym: str, page_no: int, num_of_rows: int):
    """API 를 한 번 호출해 (응답문자열, resultCode, resultMsg, totalCount, item목록) 을 돌려준다."""
    params = {
        "serviceKey": service_key,
        "LAWD_CD": sgg_cd,
        "DEAL_YMD": deal_ym,
        "pageNo": page_no,
        "numOfRows": num_of_rows,
    }
    # 연결 끊김·시간 초과는 잠깐 기다렸다 다시 시도한다 (5초 → 15초 → 45초)
    for attempt, wait in enumerate((5, 15, 45, None), start=1):
        try:
            res = requests.get(ENDPOINT, params=params, timeout=TIMEOUT)
            break
        except (requests.ConnectionError, requests.Timeout) as e:
            # 오류 문구에 요청 URL(서비스키 포함)이 들어 있으므로 키를 가린다
            why = str(e).replace(service_key, "***")
            if wait is None:
                raise ConnectionError(f"{attempt}번 시도 모두 실패: {why[:200]}") from None
            print(f"    연결 실패 ({attempt}번째) → {wait}초 후 다시 시도")
            time.sleep(wait)
    if res.status_code == 429:
        raise StopToday("HTTP 429 (요청 한도 초과)")
    res.raise_for_status()
    text = res.text
    try:
        code, msg, total, items = parse(text)
    except ET.ParseError:
        # 한도 초과 등은 XML 이 아닌 안내문으로 올 때가 있다
        if "LIMITED" in text or "EXCEEDS" in text:
            raise StopToday(text[:200])
        raise
    if code in STOP_CODES:
        raise StopToday(f"resultCode={code} {msg}")
    return text, code, msg, total, items


def get_page(service_key: str, sgg_cd: str, deal_ym: str, page_no: int):
    """저장된 XML 이 있으면 그것을 쓰고, 없으면 API 를 호출해 저장한다. (응답, 코드, 메시지, total, items, 새로받음여부)"""
    path = XML_DIR / f"{sgg_cd}_{deal_ym}_p{page_no}.xml"
    if path.exists():
        text = path.read_text(encoding="utf-8")
        code, msg, total, items = parse(text)
        return text, code, msg, total, items, False
    if OFFLINE:
        raise StopToday("저장된 XML 만 사용 중")
    text, code, msg, total, items = call_api(service_key, sgg_cd, deal_ym, page_no, NUM_OF_ROWS)
    if code in ("00", "000"):
        path.write_text(text, encoding="utf-8")
    return text, code, msg, total, items, True


def item_to_dict(item) -> dict:
    """<item> 하위 태그를 {태그명: 값} 으로. 값은 원문 그대로 둔다(쉼표·공백 포함)."""
    return {child.tag: (child.text or "") for child in item}


def main():
    global OFFLINE
    service_key = load_service_key()
    XML_DIR.mkdir(parents=True, exist_ok=True)
    sgg_codes = load_sgg_codes()
    months = list(month_range(START_YM, END_YM))

    # ────────────────────────────────────────────────────────────
    # [2] 먼저 1건만 받아 실제 필드명을 확인한다
    #     (코드에 쓰는 이름은 모두 이 출력에 있어야 한다)
    # ────────────────────────────────────────────────────────────
    probe_sgg, probe_ym = "11440", "202603"   # 마포구 2026년 3월
    print("=" * 70)
    if OFFLINE:
        print("[2] --offline : API 를 부르지 않고 저장된 XML 로만 CSV 를 만든다")
    else:
        print(f"[2] 응답 1건 확인  지역={probe_sgg}({sgg_codes.get(probe_sgg, '')})  계약년월={probe_ym}")
        try:
            text, code, msg, total, items = call_api(service_key, probe_sgg, probe_ym, 1, 1)
        except StopToday as e:
            sys.exit(f"오늘 호출 한도를 이미 다 쓴 것 같습니다 ({e}). 내일 다시 실행해 주세요.\n"
                     "  저장된 XML 로 CSV 만 만들려면:  python week4/4-1_collect_molit.py --offline")
        print(f"    resultCode = {code}   resultMsg = {msg}")
        print(f"    totalCount = {total}")
        if not items:
            print("    item 이 없습니다. 응답 앞부분:")
            print("    " + text[:500].replace("\n", "\n    "))
            sys.exit("서비스키 종류(디코딩 키인지)·파라미터 이름을 먼저 확인해 주세요.")
        sample = item_to_dict(items[0])
        print(f"    필드 {len(sample)}개:")
        for k, v in sample.items():
            print(f"      {k:<22} = {v}")
        # 공공데이터포털 정상 코드는 '00' 또는 '000' 으로 돌아온다
        if code not in ("00", "000"):
            sys.exit(f"정상 코드가 아닙니다 (resultCode={code}, {msg}).")
    print("=" * 70)

    # ────────────────────────────────────────────────────────────
    # [3][4] 지역 × 계약년월 전체 수집 (저장된 XML 은 건너뛰고 이어받기)
    # ────────────────────────────────────────────────────────────
    targets = [(sgg, ym) for sgg in sgg_codes for ym in months]
    print(f"[3] 수집 대상 {len(targets):,}개 (시군구 {len(sgg_codes)} × 월 {len(months)}, {START_YM}~{END_YM})")

    all_rows: list[dict] = []
    log_rows: list[dict] = []
    fieldnames: list[str] = []
    failed: list[tuple[str, str, str]] = []
    pending: list[tuple[str, str]] = []
    n_new_calls = 0
    stopped = "--offline (API 호출 안 함)" if OFFLINE else ""

    for i, (sgg_cd, deal_ym) in enumerate(targets, start=1):
        # 멈춘 뒤(또는 --offline)에는 API 를 부르지 않고, 저장된 XML 이 있는 대상만 CSV 에 넣는다
        if OFFLINE and not (XML_DIR / f"{sgg_cd}_{deal_ym}_p1.xml").exists():
            pending.append((sgg_cd, deal_ym))
            continue
        try:
            text, code, msg, total, items, fresh = get_page(service_key, sgg_cd, deal_ym, 1)
            n_new_calls += fresh
            if code not in ("00", "000"):
                failed.append((sgg_cd, deal_ym, f"resultCode={code} {msg}"))
                print(f"[{i}/{len(targets)}] {sgg_cd} {deal_ym}  실패: {code} {msg}")
                continue

            page_items = list(items)

            # totalCount 가 한 페이지를 넘으면 나머지 페이지도 받는다
            n_pages = (total + NUM_OF_ROWS - 1) // NUM_OF_ROWS if total else 1
            page_ok = True
            for page_no in range(2, n_pages + 1):
                _, code_p, msg_p, _, items_p, fresh_p = get_page(service_key, sgg_cd, deal_ym, page_no)
                n_new_calls += fresh_p
                if fresh_p:
                    time.sleep(SLEEP_SEC)
                if code_p not in ("00", "000"):
                    failed.append((sgg_cd, deal_ym, f"p{page_no} resultCode={code_p} {msg_p}"))
                    page_ok = False
                    break
                page_items.extend(items_p)

            rows = [item_to_dict(it) for it in page_items]
            for r in rows:
                for k in r:
                    if k not in fieldnames:
                        fieldnames.append(k)
            all_rows.extend(rows)

            # 검증용 기록: totalCount 와 실제 받은 행 수가 같아야 한다
            log_rows.append({
                "sgg_cd": sgg_cd,
                "sgg_name": sgg_codes[sgg_cd],
                "deal_ymd": deal_ym,
                "total_count": total,
                "rows_collected": len(rows),
                "pages": n_pages,
                "match": "Y" if total == len(rows) and page_ok else "N",
                "source": "api" if fresh else "cached_xml",
                "collected_at": datetime.datetime.now().isoformat(timespec="seconds"),
            })
            if fresh or total != len(rows):
                mark = "" if total == len(rows) else "   ← totalCount 불일치"
                print(f"[{i}/{len(targets)}] {sgg_cd} {sgg_codes[sgg_cd]:<12} {deal_ym}  "
                      f"total={total:<5} rows={len(rows):<5} pages={n_pages}{mark}")
            if fresh:
                time.sleep(SLEEP_SEC)

        except StopToday as e:
            pending.append((sgg_cd, deal_ym))
            if not stopped:
                stopped = str(e)
                print(f"[{i}/{len(targets)}] {sgg_cd} {deal_ym}  멈춤: {e}  → 이후는 저장된 XML 만 모은다")
            OFFLINE = True
        except KeyboardInterrupt:
            # Ctrl+C : 여기서 호출을 멈추고, 저장된 XML 로 CSV 는 만든다
            pending.append((sgg_cd, deal_ym))
            stopped = stopped or "Ctrl+C 로 중단"
            OFFLINE = True
            print(f"[{i}/{len(targets)}] Ctrl+C — 호출을 멈추고 저장된 XML 로 CSV 를 만듭니다")
        except Exception as e:                      # noqa: BLE001
            why = repr(e).replace(service_key, "***")   # 오류 문구 속 URL 에서 서비스키를 가린다
            failed.append((sgg_cd, deal_ym, why))
            print(f"[{i}/{len(targets)}] {sgg_cd} {deal_ym}  예외: {why}")
            time.sleep(SLEEP_SEC)

    # ────────────────────────────────────────────────────────────
    # [5] raw 저장 — API 필드명·값을 그대로 둔다
    #     (지금까지 저장된 XML 전체로 만들기 때문에, 이어받을 때마다 CSV 가 커진다)
    # ────────────────────────────────────────────────────────────
    OUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUT_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for r in all_rows:
            writer.writerow(r)

    with LOG_CSV.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=list(log_rows[0].keys()) if log_rows else ["sgg_cd"])
        writer.writeheader()
        writer.writerows(log_rows)

    # ────────────────────────────────────────────────────────────
    # 검증 체크리스트에 쓸 숫자를 바로 출력한다
    # ────────────────────────────────────────────────────────────
    total_sum = sum(r["total_count"] for r in log_rows)
    rows_sum  = sum(r["rows_collected"] for r in log_rows)
    mismatch  = [r for r in log_rows if r["match"] == "N"]
    xml_count = len(list(XML_DIR.glob("*.xml")))

    print("=" * 70)
    print(f"저장 완료 : {OUT_CSV}")
    print(f"  컬럼 {len(fieldnames)}개 : {fieldnames}")
    print(f"  행 수            : {len(all_rows):,}")
    print(f"  totalCount 합계  : {total_sum:,}")
    print(f"  수집 행 합계     : {rows_sum:,}   (일치: {'예' if total_sum == rows_sum else '아니오'})")
    print(f"  totalCount 불일치: {len(mismatch)}건")
    print(f"  보관한 XML       : {xml_count}개")
    print(f"  이번에 새로 호출 : {n_new_calls:,}번")
    print(f"  완료한 대상      : {len(log_rows):,} / {len(targets):,}")
    print(f"  실패             : {len(failed)}건")
    for sgg_cd, deal_ym, why in failed[:10]:
        print(f"    - {sgg_cd} {deal_ym} : {why}")
    if pending:
        print(f"  남은 대상        : {len(pending):,}개  ← {stopped}")
        print("    내일 같은 명령으로 다시 실행하면 받은 것은 건너뛰고 이어서 받습니다.")
    else:
        print("  남은 대상        : 없음 — 전체 범위 수집 완료")
    print(f"  좌표(K2) 컬럼    : {[c for c in fieldnames if c.lower() in ('lat', 'lng', 'x', 'y')] or '없음 (K1 법정동코드로 연결)'}")
    print("=" * 70)


if __name__ == "__main__":
    main()
