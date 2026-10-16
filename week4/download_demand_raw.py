#!/usr/bin/env python3
"""#shop 실습 4-1: 수요 데이터 API 원본 수집 (정제 기능 없음).

Python 3.10+, 외부 패키지 불필요. week4 폴더에 놓고 실행하세요.
  python week4/download_demand_raw.py --check
  python week4/download_demand_raw.py --probe
  python week4/download_demand_raw.py

원본 응답 JSON과 UTF-8 BOM CSV를 data/raw/demand_api/<run-id>/에 저장.
같은 run-id로 재실행하면 정상 응답을 재사용. 새 스냅샷은 --run-id 변경.
키는 shop-data/.env에서 읽으며 요청 URL/키/인증 응답은 기록하지 않습니다.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

SEOUL = {
    "sales": ("VwsmAdstrdSelngW", "OA-22175"),
    "floating": ("VwsmAdstrdFlpopW", "OA-22178"),
    "stations": ("subwayStationMaster", "OA-21232"),
}
SGIS = "https://sgisapi.kostat.go.kr/OpenAPI3"
OD_SPEC = "https://infuser.odcloud.kr/oas/docs?namespace=15097972/v1"
KST = dt.timezone(dt.timedelta(hours=9))


class CollectError(Exception):
    """사용자에게 보여도 비밀값이 없는 오류만 이 예외로 전달."""


class PopulationPayloadMissing(CollectError):
    """ODcloud가 code=0만 반환하고 데이터 본문을 누락한 경우."""


def stamp():
    return dt.datetime.now(KST).isoformat(timespec="seconds")


def load_env(path):
    values = {}
    if path.is_file():
        for line in path.read_text(encoding="utf-8-sig").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            name, value = line.removeprefix("export ").split("=", 1)
            value = value.strip()
            if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
                value = value[1:-1]
            else:
                value = value.split(" #", 1)[0].strip()
            values[name.strip()] = value
    # 명시적 실행 환경값을 우선 사용.
    for name in ("DATA_GO_KR_SERVICE_KEY", "SEOUL_OPEN_DATA_API_KEY",
                 "SGIS_SERVICE_ID", "SGIS_SECURITY_KEY"):
        if os.environ.get(name):
            values[name] = os.environ[name].strip()
    return values


def atomic_bytes(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    tmp.write_bytes(content)
    tmp.replace(path)


def save_json(path, value):
    atomic_bytes(path, json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8"))


class Client:
    def __init__(self, keys, delay=0.25):
        self.keys = keys
        self.delay = delay
        self.secrets = [v for v in keys.values() if v]
        self.token = None
        self.token_at = 0.0

    def key(self, name):
        value = self.keys.get(name, "")
        if not value or "발급받은" in value:
            raise CollectError(f".env의 {name} 항목을 확인하세요.")
        return value

    def get(self, url, params=None):
        if params:
            url += "?" + urllib.parse.urlencode(params)
        for attempt in range(3):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "shop-course-data-collector/1.0"})
                with urllib.request.urlopen(req, timeout=45) as response:
                    raw = response.read()
                time.sleep(self.delay)
                value = json.loads(raw)
                if not isinstance(value, dict):
                    raise CollectError("API가 JSON 객체를 반환하지 않았습니다.")
                return raw, value
            except urllib.error.HTTPError as exc:
                status = exc.code
                exc.close()
                if status == 429:
                    raise CollectError("HTTP 429: 호출 한도 초과. 나중에 같은 명령으로 이어받으세요.") from None
                if status >= 500 and attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise CollectError(f"HTTP {status}: 인증·신청 승인·서비스 상태를 확인하세요.") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError, OSError):
                if attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                raise CollectError("연결 또는 응답 시간 초과. 인터넷 연결을 확인하고 재실행하세요.") from None
            except (ValueError, UnicodeError):
                raise CollectError("API가 JSON 대신 다른 형식을 반환했습니다. 응답을 완료 파일로 저장하지 않았습니다.") from None

    def token_value(self):
        if self.token and time.monotonic() - self.token_at < 3 * 3600:
            return self.token
        _, obj = self.get(SGIS + "/auth/authentication.json", {
            "consumer_key": self.key("SGIS_SERVICE_ID"),
            "consumer_secret": self.key("SGIS_SECURITY_KEY"),
        })
        if str(obj.get("errCd")) != "0":
            raise CollectError("SGIS 인증 실패. 서비스 ID·보안 Key·유효기간을 확인하세요.")
        self.token = obj.get("result", {}).get("accessToken")
        if not self.token:
            raise CollectError("SGIS 인증 응답에 accessToken이 없습니다.")
        self.secrets.append(self.token)
        self.token_at = time.monotonic()
        return self.token

    def guard(self, raw):
        # 정상 데이터에 키가 반사되어 돌아오면 원문 저장을 거부합니다.
        for secret in self.secrets:
            if len(secret) >= 8:
                for variant in (secret, urllib.parse.quote(secret, safe="")):
                    if variant.encode() in raw:
                        raise CollectError("응답에서 인증정보를 감지해 저장을 중단했습니다.")

    def cached(self, path, fetch, validate):
        if path.exists():
            raw = path.read_bytes()
            self.guard(raw)
            try:
                obj = json.loads(raw)
            except ValueError:
                raise CollectError(f"저장된 JSON이 손상됐습니다: {path.name}") from None
            validate(obj)
            return obj
        raw, obj = fetch()
        validate(obj)
        self.guard(raw)
        atomic_bytes(path, raw)
        return obj


def seoul_rows(obj, service):
    body = obj.get(service)
    if not isinstance(body, dict):
        code = obj.get("RESULT", {}).get("CODE", "unknown")
        raise CollectError(f"서울 API 결과 {safe_code(code)}: 인증 또는 서비스 상태를 확인하세요.")
    if body.get("RESULT", {}).get("CODE") != "INFO-000":
        raise CollectError("서울 API 정상 코드 INFO-000이 아닙니다.")
    rows = body.get("row")
    total = body.get("list_total_count")
    if not isinstance(rows, list) or total is None:
        raise CollectError("서울 API의 row/list_total_count 필드가 없습니다.")
    return rows, int(total)


def safe_code(value):
    text = str(value)
    return text if re.fullmatch(r"[A-Za-z0-9_-]{1,24}", text) else "unknown"


def population_rows(obj):
    if not isinstance(obj.get("data"), list) or "totalCount" not in obj:
        if str(obj.get("code")) == "0":
            raise PopulationPayloadMissing("인구 API가 정상 코드만 반환하고 data/totalCount를 누락했습니다. 요청 크기를 줄여야 합니다.")
        raise CollectError(f"인구 API 데이터 누락 (code={safe_code(obj.get('code', 'unknown'))}). 인증·한도·서비스 응답을 확인하세요.")
    rows = obj["data"]
    if int(obj.get("currentCount", len(rows))) != len(rows):
        raise CollectError("인구 API currentCount와 행 수가 다릅니다.")
    return rows, int(obj["totalCount"])


def sgis_rows(obj):
    if str(obj.get("errCd")) != "0":
        raise CollectError(f"SGIS 결과 {safe_code(obj.get('errCd'))}: 연도·행정구역·인증 상태를 확인하세요.")
    rows = obj.get("result")
    if not isinstance(rows, list) or not rows:
        raise CollectError("SGIS 통계 결과가 비어 있습니다. 완료로 처리하지 않습니다.")
    return rows


def export_csv(path, rows):
    # 자료형 변환·공백 제거·행 삭제·중복 제거·열 이름 변경을 하지 않습니다.
    if not rows:
        raise CollectError("0행 응답: 원본 CSV를 완료 파일로 만들지 않았습니다.")
    columns = list(dict.fromkeys(k for row in rows for k in row))
    if any(isinstance(v, (dict, list)) for row in rows for v in row.values()):
        raise CollectError("중첩 자료형이 있어 평면 CSV로 무손실 표현할 수 없습니다.")
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".part")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    # 메모리에 CSV 전체 복사본을 만들지 않고 한 행씩 검증.
    with tmp.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        for row in rows:
            expected = {k: "" if row.get(k) is None else str(row.get(k, "")) for k in columns}
            if next(reader, None) != expected:
                raise CollectError("CSV 재읽기 검증 실패")
        if next(reader, None) is not None:
            raise CollectError("CSV 행 수 검증 실패")
    with tmp.open("rb") as f:
        digest = hashlib.sha256()
        for block in iter(lambda: f.read(1024 * 1024), b""):
            digest.update(block)
    size = tmp.stat().st_size
    tmp.replace(path)
    return {"file": str(path), "rows": len(rows), "columns": len(columns),
            "bytes": size, "sha256": digest.hexdigest(),
            "encoding": "utf-8-sig", "csv_roundtrip": "passed",
            "note": "JSON null과 빈 문자열은 CSV에서 빈 셀로 표현됨. 구분은 원본 JSON 참조."}


def paginated(fetch_page, parse, size, max_pages=20000):
    rows, total = [], None
    for page in range(1, max_pages + 1):
        chunk, current_total = parse(fetch_page(page))
        if total is None:
            total = current_total
        if total <= 0:
            raise CollectError("조회 결과 0행. 범위 또는 서비스 상태를 확인하세요.")
        if current_total != total:
            raise CollectError("수집 도중 전체 건수가 변경됐습니다. 새 --run-id로 다시 받으세요.")
        expected = min(size, total - len(rows))
        if len(chunk) != expected:
            raise CollectError(f"페이지 {page}: 예상 {expected}행 / 실제 {len(chunk)}행. 이어받기 응답을 확인하세요.")
        rows.extend(chunk)
        print(f"  페이지 {page}: {len(rows):,}/{total:,}행", flush=True)
        if len(rows) == total:
            return rows
    raise CollectError("페이지 안전 한도에 도달했습니다.")


def collect_seoul(client, folder, kind, probe=False):
    service, oa = SEOUL[kind]
    # 공식 명세의 HTTP 8088 주소. HTTPS는 2026-10-12 연결 검사에서 미지원.
    key = urllib.parse.quote(client.key("SEOUL_OPEN_DATA_API_KEY"), safe="")
    base = f"http://openapi.seoul.go.kr:8088/{key}/json/{service}"
    if probe:
        _, obj = client.get(base + "/1/1/")
        rows, total = seoul_rows(obj, service)
        return {"status": "probe_ok", "total": total, "columns": list(rows[0]) if rows else []}
    def page(number):
        start = (number - 1) * 1000 + 1
        path = folder / "api_response" / f"p{number:05d}.json"
        return client.cached(path, lambda: client.get(f"{base}/{start}/{start+999}/"),
                             lambda obj: seoul_rows(obj, service))
    rows = paginated(page, lambda obj: seoul_rows(obj, service), 1000)
    result = export_csv(folder / f"seoul_{kind}_raw.csv", rows)
    quarters = sorted({str(r["STDR_YYQU_CD"]) for r in rows if "STDR_YYQU_CD" in r})
    result.update(status="complete", portal_url=f"https://data.seoul.go.kr/dataList/{oa}/A/1/datasetView.do",
                  scope="API가 반환한 전체 행 (과거 ZIP과 별도)", observed_quarters=quarters,
                  count_check="passed")
    return result


def population_targets(spec, months):
    targets = []
    for path, item in spec.get("paths", {}).items():
        summary = item.get("get", {}).get("summary", "")
        dates = re.findall(r"(20\d{6})", summary)
        if path.startswith("/15097972/v1/") and dates:
            targets.append((dates[-1], path))
    targets.sort()
    if not targets:
        raise CollectError("공식 명세에서 인구 API의 월별 경로를 찾지 못했습니다.")
    if months == "latest":
        return targets[-1:]
    if months != "all":
        selected = set(months.split(","))
        targets = [t for t in targets if t[0][:6] in selected]
        if {t[0][:6] for t in targets} != selected:
            raise CollectError("요청한 인구 기준월 일부가 API 명세에 없습니다.")
    return targets


def population_month_pages(client, sub, fetch):
    # 페이지 크기가 달라지면 같은 page 번호가 다른 행을 뜻하므로 캐시도 분리.
    state_path = sub / "page_size.json"
    sizes = [100, 10, 1]
    if state_path.exists():
        saved_size = json.loads(state_path.read_text(encoding="utf-8"))["perPage"]
        if saved_size not in sizes:
            raise CollectError("인구 페이지 크기 기록이 올바르지 않습니다.")
        sizes = sizes[sizes.index(saved_size):]
    for size in sizes:
        save_json(state_path, {"perPage": size})
        def page(number):
            cache = sub / "api_response" / f"per_page_{size}" / f"p{number:05d}.json"
            return client.cached(cache, lambda: fetch(number, size), population_rows)
        try:
            return paginated(page, population_rows, size), size
        except PopulationPayloadMissing:
            if size == 1:
                raise
            print(f"  데이터 본문 누락: {size}행보다 작은 요청으로 해당 월을 다시 구성합니다.", flush=True)
    raise CollectError("인구 페이지 수집 실패")


def collect_population(client, folder, months, probe=False):
    key = urllib.parse.unquote(client.key("DATA_GO_KR_SERVICE_KEY"))
    if probe:
        _, spec = client.get(OD_SPEC)
    else:
        spec = client.cached(folder / "api_spec.json", lambda: client.get(OD_SPEC),
                             lambda obj: population_targets(obj, months))
    targets = population_targets(spec, "latest" if probe else months)
    outputs = []
    for date, path in targets:
        print(f"[population] 기준월 {date[:6]}", flush=True)
        def fetch(number, size):
            return client.get("https://api.odcloud.kr/api" + path,
                              {"serviceKey": key, "page": number, "perPage": size})
        if probe:
            _, obj = fetch(1, 1)
            rows, total = population_rows(obj)
            return {"status": "probe_ok", "date": date, "total": total, "columns": len(rows[0]) if rows else 0}
        sub = folder / date[:6]
        rows, page_size = population_month_pages(client, sub, fetch)
        output = export_csv(sub / "population_raw.csv", rows)
        output.update(date=date, api_path=path, status="complete", count_check="passed", per_page=page_size)
        save_json(sub / "result.json", output)
        outputs.append(output)
    return {"status": "complete", "scope": "전국, 공식 API 명세에서 선택된 기준월",
            "portal_url": "https://www.data.go.kr/data/15097972/fileData.do", "files": outputs}


def check_codes(rows, digits, parent=""):
    codes = [str(row.get("adm_cd", "")) for row in rows]
    lengths = (digits,) if isinstance(digits, int) else digits
    if len(codes) != len(set(codes)) or any(not c.isascii() or not c.isdigit() or len(c) not in lengths or not c.startswith(parent) for c in codes):
        raise CollectError("SGIS 응답의 행정구역 단계·코드 중복 검사 실패")
    return codes


def collect_sgis(client, folder, years, probe=False):
    def fetch(year, adm, low):
        params = {"year": year, "low_search": low, "accessToken": client.token_value()}
        if adm:
            params["adm_cd"] = adm
        raw, obj = client.get(SGIS + "/stats/company.json", params)
        if str(obj.get("errCd")) == "-401":
            client.token = None
            params["accessToken"] = client.token_value()
            raw, obj = client.get(SGIS + "/stats/company.json", params)
        return raw, obj
    if probe:
        _, obj = fetch(years[0], "", 1)
        provinces = check_codes(sgis_rows(obj), 2)
        _, obj = fetch(years[0], provinces[0], 1)
        districts = check_codes(sgis_rows(obj), 5, provinces[0])
        _, obj = fetch(years[0], districts[0], 1)
        rows = sgis_rows(obj)
        check_codes(rows, (7, 8), districts[0])
        if any("corp_cnt" not in row or "tot_worker" not in row for row in rows):
            raise CollectError("SGIS 표본에 사업체수·종사자수가 없습니다.")
        return {"status": "probe_ok", "year": years[0], "provinces": len(provinces),
                "sample_district": districts[0], "sample_rows": len(rows), "columns": list(rows[0])}
    outputs = []
    for year in years:
        sub = folder / str(year)
        def query(adm):
            path = sub / "api_response" / f"children_{adm or 'nation'}.json"
            return sgis_rows(client.cached(path, lambda: fetch(year, adm, 1), sgis_rows))
        provinces = query("")
        province_codes = check_codes(provinces, 2)
        rows, districts = [], []
        for province in province_codes:
            district_rows = query(province)
            district_codes = check_codes(district_rows, 5, province)
            districts.extend(district_codes)
            for district in district_codes:
                chunk = query(district)
                # 구 명세 7자리, 현재(2026-10 확인) 8자리. 자르지 않고 원본 보존.
                check_codes(chunk, (7, 8), district)
                if any("corp_cnt" not in r or "tot_worker" not in r for r in chunk):
                    raise CollectError("SGIS 응답에 사업체수·종사자수 필드가 없습니다.")
                rows.extend(chunk)
                print(f"[sgis {year}] {district}: {len(chunk)}행 / 누적 {len(rows):,}행", flush=True)
        check_codes(rows, (7, 8))
        result = export_csv(sub / "sgis_company_raw.csv", rows)
        result.update(status="complete", year=year, provinces=len(province_codes), districts=len(districts),
                      hierarchy_check="passed", count_check="not_available",
                      scope="해당 연도 SGIS API가 반환한 전국 읍면동; 비공개/미제공 지역은 완전성 보장 불가",
                      note="adm_cd는 SGIS 통계코드이며 행안부 행정동 코드와 직접 조인 금지. year는 폴더·메타데이터에 기록. totalCount 미제공.")
        save_json(sub / "result.json", result)
        outputs.append(result)
    return {"status": "complete", "files": outputs,
            "portal_url": "https://link.mods.go.kr/developer/html/openApi/api/data.html"}


def arguments():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1], help="프로젝트 루트")
    p.add_argument("--dataset", choices=["all", "population", "sgis", *SEOUL], default="all")
    p.add_argument("--months", default="all", help="인구: all(공식 명세 전체), latest, 또는 202608,202609")
    p.add_argument("--sgis-years", default="2024", help="SGIS: 2024 또는 2023,2024 (2024 응답 확인됨)")
    p.add_argument("--run-id", default="first_run", help="이어받기 폴더명; 날짜가 바뀌어도 유지. 새 수집은 다른 이름")
    p.add_argument("--check", action="store_true", help="키 항목 유무·경로만 확인. 네트워크·다운로드 없음")
    p.add_argument("--probe", action="store_true", help="데이터별 소량 연결 확인. 원본 파일 저장 없음")
    return p.parse_args()


def main():
    args = arguments()
    if not re.fullmatch(r"[A-Za-z0-9_-]+", args.run_id):
        raise CollectError("run-id에는 영문·숫자·밑줄·하이픈만 사용하세요.")
    if args.months not in ("all", "latest") and not re.fullmatch(r"20\d{2}(?:0[1-9]|1[0-2])(?:,20\d{2}(?:0[1-9]|1[0-2]))*", args.months):
        raise CollectError("months는 all, latest 또는 YYYYMM 쉼표 목록이어야 합니다.")
    if not re.fullmatch(r"20\d{2}(?:,20\d{2})*", args.sgis_years):
        raise CollectError("sgis-years는 연도 쉼표 목록이어야 합니다.")
    years = list(dict.fromkeys(int(x) for x in args.sgis_years.split(",")))
    root = args.root.resolve()
    env = root / "shop-data" / ".env"
    client = Client(load_env(env))
    selected = ["population", "sgis", *SEOUL] if args.dataset == "all" else [args.dataset]
    print(f"프로젝트: {root}\n환경파일: {env}")
    needed = []
    for name in selected:
        needed.extend(["DATA_GO_KR_SERVICE_KEY"] if name == "population" else
                      ["SGIS_SERVICE_ID", "SGIS_SECURITY_KEY"] if name == "sgis" else ["SEOUL_OPEN_DATA_API_KEY"])
    missing = []
    for name in dict.fromkeys(needed):
        try:
            client.key(name)
            print(f"{name}: 설정됨 (값 숨김)")
        except CollectError:
            missing.append(name)
            print(f"{name}: 미설정")
    out = root / "data" / "raw" / "demand_api" / args.run_id
    print(f"저장 위치: {out}\n인구 범위: {args.months} / SGIS 연도: {years} / 서울: API 전체")
    if args.check:
        return 1 if missing else 0
    manifest_path = out / "manifest.json"
    config = {"population_months": args.months, "sgis_years": years, "collector_version": 1}
    manifest = {"started_at": stamp(), "config": config, "datasets": {}}
    if not args.probe:
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            if manifest.get("config") != config:
                raise CollectError("기존 수집과 범위가 다릅니다. 새 --run-id를 지정하세요.")
        save_json(manifest_path, manifest)
    failed = False
    for name in selected:
        print(f"\n[시작] {name}", flush=True)
        if not args.probe:
            manifest["datasets"][name] = {"status": "running", "started_at": stamp()}
            save_json(manifest_path, manifest)
        try:
            folder = out / name
            if name == "population":
                result = collect_population(client, folder, args.months, args.probe)
            elif name == "sgis":
                result = collect_sgis(client, folder, years, args.probe)
            else:
                result = collect_seoul(client, folder, name, args.probe)
            print(f"[완료] {name}: {result['status']}", flush=True)
            if args.probe:
                print(json.dumps(result, ensure_ascii=False))
        except (CollectError, OSError, ValueError, KeyError, TypeError) as exc:
            failed = True
            message = str(exc) if isinstance(exc, CollectError) else f"로컬 처리 오류 ({type(exc).__name__})"
            result = {"status": "failed", "message": message}
            print(f"[실패] {name}: {message}", flush=True)
        except KeyboardInterrupt:
            if not args.probe:
                manifest["datasets"][name] = {"status": "interrupted", "at": stamp()}
                save_json(manifest_path, manifest)
            print("\n중단됨. 저장된 정상 응답은 다음 실행에서 재사용합니다.")
            return 130
        if not args.probe:
            result["finished_at"] = stamp()
            manifest["datasets"][name] = result
            save_json(manifest_path, manifest)
    print("\n선택한 데이터 수집 실패 있음" if failed else "\n선택한 데이터 처리 완료")
    if not args.probe:
        print(f"검증/진행 기록: {manifest_path}")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CollectError as exc:
        print(f"[중단] {exc}")
        sys.exit(1)
