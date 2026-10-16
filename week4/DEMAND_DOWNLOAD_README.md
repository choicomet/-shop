# #shop 수요 데이터 원본 수집 (실습 4-1)

작성일: 2026-10-12 (한국 시간)

다운로드 파일: `week4/download_demand_raw.py`

이 코드는 API 원본 JSON과 원본 필드 그대로의 CSV만 만듭니다. 정제, 결측값 대체, 필터링, 중복 제거, 코드 변환은 하지 않습니다. 기존 비용·공간 파일과 과거 다운로드 파일을 읽거나 수정하지 않습니다. 기존 ZIP과 이번 API 수집분을 합치지 않습니다.

## PowerShell에서 실행

```powershell
Set-Location -LiteralPath 'C:\github Work\#shop'
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py' --check
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py'
```

Python 3.10 이상, 표준 라이브러리만 사용합니다. 별도 pip 설치가 필요 없습니다.
실행 위치가 달라도 `week4`에 저장된 스크립트가 프로젝트 루트를 찾습니다.

## 인증키

`shop-data/.env`의 다음 이름을 읽습니다. 기존 키를 지우지 마세요. 값은 문서·로그에 적지 않으며 `.env`를 GitHub에 올리지 마세요.

```dotenv
DATA_GO_KR_SERVICE_KEY=공공데이터포털_인증키
SEOUL_OPEN_DATA_API_KEY=서울시_일반_인증키
SGIS_SERVICE_ID=SGIS_서비스_ID
SGIS_SECURITY_KEY=SGIS_보안_Key
```

공공데이터포털 키는 인구 API 활용신청이 승인된 키여야 합니다. 인코딩 키와 디코딩 키 모두 처리합니다. SGIS 토큰은 메모리에서만 보관하며 인증 응답은 저장하지 않습니다.

## 기본 수집 범위

| 데이터 | 수집 범위 | 원본 CSV 위치 (`data/raw/demand_api/first_run/` 아래) |
|---|---|---|
| 주민등록 인구 | 공식 ODcloud 명세에 있는 전국 전체 기준월 | `population/YYYYMM/population_raw.csv` |
| SGIS 사업체·종사자 | 2024년 전국, API가 반환하는 읍면동 | `sgis/2024/sgis_company_raw.csv` |
| 서울 추정매출-행정동 | API가 제공하는 전체 행 | `sales/seoul_sales_raw.csv` |
| 서울 길단위인구-행정동 | API가 제공하는 전체 행 | `floating/seoul_floating_raw.csv` |
| 서울 역사마스터 | API가 제공하는 전체 행 | `stations/seoul_stations_raw.csv` |

SGIS의 2024년은 정상 응답을 확인한 기본값이며 '가능한 모든 연도' 또는 '최신 연도 자동 선택'이라는 뜻이 아닙니다. 다른 연도는 아래 옵션으로 명시합니다. 제공되지 않는 연도를 지정하면 실패를 기록하고 임의로 다른 연도로 대체하지 않습니다.

인구는 월마다 API 주소가 달라 공식 명세에서 경로를 찾습니다. 해당 run의 명세는 `population/api_spec.json`으로 고정하여 이어받는 동안 범위가 바뀌지 않게 합니다. 목록에 없는 과거 기간까지 확보했다고 표시하지 않습니다.

서울 API는 공식 명세의 HTTP 8088 주소를 사용합니다(HTTPS 접속은 2026-10-12 검사에서 실패). 요청 URL은 로그에 남기지 않습니다.

## 이어받기와 선택 실행

중단되면 **같은 명령**을 다시 실행하세요. 날짜가 바뀌어도 `first_run` 폴더를 사용하므로 받은 JSON을 재사용합니다. 다 받은 CSV도 캐시에서 다시 구성·검증할 수 있습니다. 원본 응답 폴더를 지우지 마세요.

```powershell
# 인구만, 기본 전체 월
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py' --dataset population

# SGIS만
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py' --dataset sgis

# 서울 추정매출만 (다른 선택값: floating, stations)
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py' --dataset sales

# 최신 인구 한 달만 별도 폴더에
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py' --dataset population --months latest --run-id population_latest

# SGIS 여러 연도는 별도 폴더에
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py' --dataset sgis --sgis-years 2023,2024 --run-id sgis_2023_2024

# 연결만 소량 확인 (원본 파일 저장 없음)
& '.\shop-data\.venv\Scripts\python.exe' '.\week4\download_demand_raw.py' --probe
```

인구 월·SGIS 연도 설정을 바꿀 때는 새 `--run-id`를 사용합니다. 새로 갱신된 데이터를 받으려면 `--run-id 202611_update`처럼 새 이름을 지정합니다. 정제본은 향후 별도 정제 코드가 `data/clean/`에 생성하도록 합니다.

## 진행/완료 판단

- `[완료] ... complete`: 그 데이터의 지정 범위 처리 완료.
- `[실패]`: 해당 데이터는 완료가 아닙니다. 다른 데이터는 계속 처리합니다.
- 중간 중단·실패 시 받은 정상 JSON은 남습니다. CSV는 검증에 성공한 단위만 최종 이름으로 저장됩니다.
- `manifest.json`에 각 데이터의 상태, 실제 범위, 파일별 행 수/열 수/크기/SHA256, 검증 결과가 기록됩니다.
- 인구는 기준월마다 별도 CSV입니다. 전체 월 도중 실패해도 앞선 월의 CSV와 `result.json`은 남습니다.
- 호출 한도나 승인 문제면 같은 명령으로 나중에 재실행하세요. JSON이 손상됐다는 오류나 수집 도중 총 건수 변경 오류는 새 `--run-id`로 다시 수집하세요.
- JSON의 null과 빈 문자열은 CSV에서 둘 다 빈 셀이 됩니다. 정확한 구분은 원본 JSON에 보존됩니다.
- SGIS `adm_cd`는 통계지역 코드입니다. 행안부 행정동 코드와 바로 조인하면 안 됩니다. SGIS는 전체 건수를 제공하지 않아 인구·서울처럼 totalCount 일치 검증을 할 수 없습니다. 응답한 지역 계층과 중복 코드만 검증하며, 비공개·미제공 지역의 완전성은 별도 검토해야 합니다.
- SGIS 구 명세의 읍면동 코드는 7자리지만 실제 2024년 응답은 8자리였습니다. 7·8자리 모두 검증하며 임의로 끝자리를 자르지 않습니다.

## 실습 4-1 체크리스트

작성 단계 확인과 실제 전체 다운로드 완료를 구분합니다.

- [x] `.env` 항목 존재 확인 (값 출력 없음).
- [x] 5종 API 소량 연결 성공 확인 (2026-10-12).
- [x] 다운로드와 정제 코드 분리: 이 파일에는 정제 기능이 없음.
- [ ] 사용자가 전체 다운로드 실행.
- [ ] `manifest.json`의 선택한 데이터 상태가 모두 `complete`인지 확인.
- [ ] 인구·서울 API 전체 건수와 받은 행 수 일치 확인.
- [ ] SGIS 요청 연도와 반환된 지역 범위 확인; totalCount 검증 불가 사실 명시.
- [ ] CSV 한글·코드 앞자리·원본 열 이름·JSON 원본 보존 확인.
- [ ] 실제 수집 범위·수집일을 카탈로그에 반영 (4-3 별도 작업).

소량 검증에서 확인된 전체 건수: 인구 2026-09 3,619행(230열), 서울 추정매출 376,485행, 길단위인구 9,350행, 역사마스터 784행. 이는 API가 보고한 건수이며 전체 파일을 다운로드했다는 뜻이 아닙니다. 실제 실행 시 갱신될 수 있습니다.

## 공식 명세

- [주민등록 인구](https://www.data.go.kr/data/15097972/fileData.do)
- [인구 API Swagger JSON](https://infuser.odcloud.kr/oas/docs?namespace=15097972/v1)
- [SGIS 사업체 통계](https://link.mods.go.kr/developer/html/openApi/api/data.html)
- [서울 추정매출](https://data.seoul.go.kr/dataList/OA-22175/S/1/datasetView.do?tab=A)
- [서울 길단위인구](https://data.seoul.go.kr/dataList/OA-22178/S/1/datasetView.do?tab=A)
- [서울 역사마스터](https://data.seoul.go.kr/dataList/OA-21232/A/1/datasetView.do)

## 팀원의 GitHub 분할 압축 파일

2026-10-12 확인 시 `choicomet/-shop`의 main에는 `shop_데이터셋_날짜통합ver.7z.001`(23MiB)만 있었습니다. 아직 업로드 진행 중일 수 있습니다. 분할 파일의 최종 개수는 확인되지 않았습니다.

팀원이 업로드를 끝내면 `.001`, `.002`, ... 마지막 조각까지 같은 폴더에 내려받고 7-Zip에서 `.001`을 열어 검사·압축 해제하세요. `.001`만 받아서 원본 전체라고 간주하거나 각 조각을 따로 압축 해제하지 마세요. 압축 조각은 보관하고, 풀어낸 파일은 API 새 수집 폴더와 다른 `data/raw/team_received/수신일/` 폴더로 구분하는 것이 좋습니다. 현재 작업에서는 팀원 압축파일을 내려받거나 풀지 않았습니다.
