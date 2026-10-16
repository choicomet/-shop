# 실습 4-1 : OpenAPI 수집 — CS-01~04 한국부동산원 상업용부동산 임대동향 (소규모 상가)
#   python week4/4-1_collect_rone.py
#
# API : R-ONE 부동산통계 Open API (기술문서_부동산통계 Open API 서비스_240905)
#   SttsApiTbl.do      서비스 통계목록   → 통계표ID(STATBL_ID)·주기코드 찾기
#   SttsApiTblData.do  통계 조회         → 실제 값
#   인증키 : R-ONE → Open API → 인증키 발급 (공공데이터포털 키와 다름)
#
# 하는 일
#   [1] 인증키를 shop-data/.env 의 RONE_API_KEY 에서만 읽는다
#   [2] 통계목록에서 우리 통계 4종의 표 ID 를 이름으로 찾아 출력한다
#       (표본 개편 때마다 표가 나뉘어 있어 시기별 표를 모두 받는다: 2013년~ / 2017~18 / … / 2024년3분기~)
#   [3] 표마다 pSize=1 로 한 건만 받아 실제 필드명을 확인한다
#   [4] 기간을 지정하지 않고, list_total_count 로 페이지 수를 계산해 제공되는 전체 기간을 받는다
#   [5] 응답 XML 원본을 보관하고, 필드명·값을 바꾸지 않은 raw CSV 를 저장한다 (공백도 자르지 않는다)
#       시기별 표는 한 CSV 로 이어 붙인다. 행마다 STATBL_ID 가 있어 어느 표에서 왔는지 구분된다
#
# 결과
#   data/raw/rone/api_response/*.xml
#   data/raw/rone/_stat_list.csv          (통계목록 원본 — ID 를 어떻게 찾았는지 근거)
#   data/raw/rone_rent_raw.csv            CS-01 임대료
#   data/raw/rone_floor_raw.csv           CS-02 층별 임대료·효용비율
#   data/raw/rone_vacancy_raw.csv         CS-03 공실률
#   data/raw/rone_convrate_raw.csv        CS-04 전환율
#   data/raw/rone/_collect_log.csv        (표별 list_total_count·행수·수집시각)

import os
import csv
import sys
import time
import pathlib
import datetime
import xml.etree.ElementTree as ET

import requests

BASE = "https://www.reb.or.kr/r-one/openapi"

P_SIZE        = 1000       # 한 번에 최대 1,000건 (문서 ERROR-336)
SLEEP_SEC     = 0.3
TIMEOUT       = 30

# 통계표 이름으로 ID 를 찾는 규칙. 이름에 아래 단어가 모두 들어 있어야 한다(공백 무시).
TARGETS = {
    "CS-01": {"file": "rone_rent_raw.csv",     "must": ["소규모", "지역별임대료"]},
    "CS-02": {"file": "rone_floor_raw.csv",    "must": ["소규모", "층별"]},
    "CS-03": {"file": "rone_vacancy_raw.csv",  "must": ["소규모", "공실률"]},
    "CS-04": {"file": "rone_convrate_raw.csv", "must": ["소규모", "전환율"]},
}
# 이름 규칙 대신 표 ID 를 직접 정하고 싶으면 여기에 적는다 (예: "CS-01": ["A_2024_00279", "T248223134698125"])
STATBL_ID_OVERRIDE: dict[str, list[str]] = {}

ROOT     = pathlib.Path(__file__).resolve().parents[1]
RAW_DIR  = ROOT / "data" / "raw"
XML_DIR  = RAW_DIR / "rone" / "api_response"
LIST_CSV = RAW_DIR / "rone" / "_stat_list.csv"
LOG_CSV  = RAW_DIR / "rone" / "_collect_log.csv"


def load_key() -> str:
    """인증키는 .env 에서만 읽는다. 코드·로그·결과 파일에 키를 남기지 않는다."""
    key = os.environ.get("RONE_API_KEY")
    if key:
        return key.strip()
    env_path = ROOT / "shop-data" / ".env"
    if env_path.exists():
        for line in env_path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.split("=", 1)
            if name.strip() == "RONE_API_KEY":
                return value.strip().strip('"').strip("'")
    sys.exit("shop-data/.env 에 RONE_API_KEY 가 없습니다.  RONE_API_KEY=발급받은키  한 줄을 넣어 주세요.")


def call(service: str, key: str, **params):
    """API 한 번 호출 → (응답문자열, 결과코드, 메시지, list_total_count, row 목록)."""
    q = {"KEY": key, "Type": "xml", **params}
    try:
        res = requests.get(f"{BASE}/{service}", params=q, timeout=TIMEOUT)
        res.raise_for_status()
    except requests.RequestException as e:
        # 오류 문구에 요청 URL(인증키 포함)이 들어 있으므로 키를 가린다
        sys.exit(f"{service} 호출 실패: {str(e).replace(key, '***')[:300]}")
    text = res.text
    root = ET.fromstring(text)
    code = (root.findtext(".//RESULT/CODE") or root.findtext(".//CODE") or "").strip()
    msg  = (root.findtext(".//RESULT/MESSAGE") or root.findtext(".//MESSAGE") or "").strip()
    tot  = (root.findtext(".//list_total_count") or "0").strip()
    rows = root.findall(".//row")
    return text, code, msg, int(tot) if tot.isdigit() else 0, rows


def row_to_dict(row) -> dict:
    return {c.tag: (c.text or "") for c in row}


def ok(code: str) -> bool:
    return code.endswith("000")          # 정상: INFO-000


def fetch_all(service: str, key: str, tag: str, **params):
    """list_total_count 를 보고 모든 페이지를 받는다. 페이지마다 XML 원본을 저장한다."""
    text, code, msg, total, rows = call(service, key, pIndex=1, pSize=P_SIZE, **params)
    if not ok(code):
        return code, msg, 0, [], 0
    (XML_DIR / f"{tag}_p1.xml").write_text(text, encoding="utf-8")
    out = [row_to_dict(r) for r in rows]
    n_pages = max(1, (total + P_SIZE - 1) // P_SIZE)
    for p in range(2, n_pages + 1):
        time.sleep(SLEEP_SEC)
        text, code_p, msg_p, _, rows = call(service, key, pIndex=p, pSize=P_SIZE, **params)
        if not ok(code_p):
            return code_p, msg_p, total, out, p - 1
        (XML_DIR / f"{tag}_p{p}.xml").write_text(text, encoding="utf-8")
        out.extend(row_to_dict(r) for r in rows)
    return code, msg, total, out, n_pages


def write_csv(path: pathlib.Path, rows: list[dict]):
    fields: list[str] = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(rows)
    return fields


def main():
    key = load_key()
    XML_DIR.mkdir(parents=True, exist_ok=True)

    # [2] 통계목록에서 우리 통계표 찾기
    print("=" * 70)
    print("[2] 서비스 통계목록 조회 (SttsApiTbl)")
    code, msg, total, stat_list, _ = fetch_all("SttsApiTbl.do", key, "stat_list")
    print(f"    결과코드 = {code}  {msg}   통계표 {total}개")
    if not ok(code):
        sys.exit("인증키가 맞는지(ERROR-290), 발급이 끝났는지 먼저 확인해 주세요.")
    write_csv(LIST_CSV, stat_list)

    chosen = {}
    for ds_id, t in TARGETS.items():
        if ds_id in STATBL_ID_OVERRIDE:
            ids = STATBL_ID_OVERRIDE[ds_id]
            hit = [r for r in stat_list if r.get("STATBL_ID") in ids]
        else:
            hit = [r for r in stat_list
                   if all(w in r.get("STATBL_NM", "").replace(" ", "") for w in t["must"])
                   and r.get("DTACYCLE_CD") == "QY"]
        print()
        print(f"    {ds_id} 시기별 표 {len(hit)}개 (모두 받는다)")
        for r in hit:
            print(f"      {r.get('STATBL_ID')}  [{r.get('DTACYCLE_CD')}]  {r.get('STATBL_NM')}  "
                  f"({r.get('DATA_START_YY')}~{r.get('DATA_END_YY')})")
        if not hit:
            print()
            sys.exit(f"{ds_id} 통계표를 찾지 못했습니다. _stat_list.csv 를 보고 "
                     f"STATBL_ID_OVERRIDE 에 표 ID 를 적고 다시 실행해 주세요.")
        chosen[ds_id] = hit
    print("=" * 70)

    # [3] 통계마다 첫 표에서 1건만 받아 필드 확인
    for ds_id, metas in chosen.items():
        _, code, msg, total, rows = call(
            "SttsApiTblData.do", key, pIndex=1, pSize=1,
            STATBL_ID=metas[0]["STATBL_ID"], DTACYCLE_CD="QY")
        print(f"[3] {ds_id} 응답 1건 확인  결과코드={code}  list_total_count={total}")
        if rows:
            for k, v in row_to_dict(rows[0]).items():
                print(f"      {k:<18} = {v}")
        time.sleep(SLEEP_SEC)
    print("=" * 70)

    # [4][5] 전체 수집 — 기간 지정 없이 표마다 전부, 통계마다 한 CSV 로
    log = []
    for ds_id, metas in chosen.items():
        ds_rows = []
        for meta in metas:
            sid = meta["STATBL_ID"]
            code, msg, total, rows, pages = fetch_all(
                "SttsApiTblData.do", key, f"{ds_id}_{sid}",
                STATBL_ID=sid, DTACYCLE_CD="QY")
            ds_rows.extend(rows)
            quarters = sorted({r.get("WRTTIME_IDTFR_ID", "") for r in rows})
            log.append({
                "dataset_id": ds_id, "statbl_id": sid, "statbl_nm": meta.get("STATBL_NM", ""),
                "result_code": code, "list_total_count": total, "rows_collected": len(rows),
                "pages": pages, "match": "Y" if total == len(rows) else "N",
                "quarters": ";".join(quarters),
                "collected_at": datetime.datetime.now().isoformat(timespec="seconds"),
            })
            print(f"[4] {ds_id} {sid}  결과코드={code}  total={total}  rows={len(rows)}  "
                  f"분기 {len(quarters)}개 {quarters[:1]}~{quarters[-1:]}")
            time.sleep(SLEEP_SEC)
        out = RAW_DIR / TARGETS[ds_id]["file"]
        fields = write_csv(out, ds_rows) if ds_rows else []
        print(f"    → {out.name}  {len(ds_rows):,}행  컬럼 {len(fields)}개: {fields}")

    write_csv(LOG_CSV, log)

    print("=" * 70)
    print("검증용 요약")
    for r in log:
        print(f"  {r['dataset_id']} {r['statbl_id']:<18} total={r['list_total_count']:<6} rows={r['rows_collected']:<6} "
              f"일치={r['match']}  분기 {len(r['quarters'].split(';'))}개")
    print(f"  보관한 XML: {len(list(XML_DIR.glob('*.xml')))}개")
    print("  좌표(K2) 컬럼: 없음 — 상권 이름(CLS_NM)으로 SP-01 상권 구획도와 연결")
    print("=" * 70)


if __name__ == "__main__":
    main()
