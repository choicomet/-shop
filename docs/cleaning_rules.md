# 정제 규칙서 (P4 · 5장)

- 작성일: 2026-10-16
- 원칙: 원본(data/raw · shop-data/raw · data/raw/team_received) 불변, 정제 사본은 data/clean/, 보류 행은 data/review/
- 건수: 모든 컬럼 규칙의 '바뀐 칸 · 보류 칸', 행 규칙의 '줄어든 행 · 보류 행' 을 logs/ 에 남김 (영향 0 인 규칙도 남김)
- 4-2 점검 보고서: data/check/4-2_check_report.md (문제를 찾은 곳) → 이 규칙서 (문제를 고친 곳)

## 데이터셋 요약

| 번호 | ID | 데이터 | 원본 행 | 정제 행 | 보류 행 | 연결키 | 정제 파일 |
|---|---|---|---|---|---|---|---|
| 1 | CS-01 | 부동산원 임대료 | 10,572 | 9,912 | 660 | K4 | 01_rone_rent_area.csv, 01_rone_rent_region.csv |
| 2 | CS-02 | 부동산원 층별 임대료·효용비율 | 53,882 | 25,441 | 3,000 | K4 | 02_rone_floor_area.csv, 02_rone_floor_region.csv |
| 3 | CS-03 | 부동산원 공실률 | 10,568 | 9,912 | 656 | K4 | 03_rone_vacancy_area.csv, 03_rone_vacancy_region.csv |
| 4 | CS-04 | 부동산원 전환율 | 10,568 | 9,912 | 656 | K4 | 04_rone_convrate_area.csv, 04_rone_convrate_region.csv |
| 5 | CS-05 | 국토부 상업업무용 매매 실거래가 | 1,564,522 | 1,522,369 | 42,153 | K1;K4 | 05_molit_trade.csv |
| 6 | SP-01 | 부동산원 상권 구획도 | 368 | 1,186 | 0 | K2;K4 | 06_trade_area.csv, 06_trade_area_survey_type.csv, 06_trade_area.geojson |
| 7 | ST-01 | 소진공 상가(상권)정보 | 2,772,484 | 2,772,484 | 0 | K1;K2;K3;K5 | 07_sbiz_store.csv |
| 8 | ST-02 | 상권업종 코드표 | 247 | 247 | 0 | K5 | 08_industry_code.csv |
| 9 | ST-03 | 휴게음식점 인허가 — 전국 전체 이력 | 649,708 | 649,708 | 0 | K1;K2;K3;K4 | 09_food_license_rest_history.csv |
| 10 | ST-04 | 휴게·일반음식점 인허가 — 2026-06-30 영업 중(통합) | 821,775 | 820,787 | 988 | K1;K2;K3;K4 | 10_food_license_open.csv |
| 11 | ST-05 | 서울 상권분석서비스 점포-행정동 | 211,832 | 211,832 | 0 | K1;K4;K5 | 11_seoul_store_dong.csv |
| 12 | DM-01 | 행정동 성별·연령별 주민등록 인구 | 201,612 | 201,612 | 0 | K1;K4 | 12_population.csv |
| 13 | DM-02 | SGIS 사업체·종사자(읍면동) | 3,554 | 3,806 | 0 | K1;K4 | 13_sgis_dong.csv, 13_sgis_sigungu_total.csv |
| 14 | DM-03 | 서울 추정매출-행정동 | 376,485 | 376,485 | 2 | K1;K4;K5 | 14_seoul_sales.csv |
| 15 | DM-04 | 서울 길단위인구-행정동 | 9,350 | 9,350 | 0 | K1;K4 | 15_seoul_street_population.csv |
| 16 | DM-05 | 서울 역사마스터 | 784 | 784 | 0 | K2 | 16_station.csv |

> 정제 행이 원본보다 적은데 보류가 그만큼 없는 표는 '펼치기(긴 → 넓은)'로 행이 합쳐진 경우다(부동산원 층별 등). 정제 행이 원본보다 많은 표는 한 표를 둘로 나눈 경우다(SGIS 읍면동 + 시군구 합계, 구획도 상권 + 조사유형).

## 규칙 목록

| 규칙ID | 대상 컬럼 | 조건 | 처리 | 영향 건수 | 보류 |
|---|---|---|---|---|---|
| CS-01-R01 | `WRTTIME_IDTFR_ID → quarter` | 전체 | quarter_iso: 정규식 ^(\d{4})0([1-4])$ → YYYY-Qn | 10,572 | 0 |
| CS-01-R02 | `CLS_NM → area_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-01-R03 | `CLS_FULLNM → area_fullname` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-01-R04 | `ITM_NM → item` | 전체 | label_fix: 표기 통일 전환률→전환율 | 0 | 0 |
| CS-01-R05 | `DTA_VAL → value` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| CS-01-R06 | `UI_NM → unit` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-01-R07 | `DTACYCLE_CD, GRP_ID, ITM_ID, ITM_FULLNM, WRTTIME_DESC, GRP_ID, GRP_NM, GRP_FULLNM` | 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 | 정제본에서 뺌 (원본에는 그대로 있음) | 8 | 0 |
| CS-01-R08 | `행 전체` | 상권 이름(area_name)이 빈 값 | hold_missing_key: 보류 파일로 분리(기본키 없음) | 660 | 660 |
| CS-01-R09 | `구조` | 값 컬럼 하나에 여러 항목(긴 형태) | split/pivot: 항목을 단위 붙은 컬럼으로 폄 (rent_krw1000_per_m2) | 0 | 0 |
| CS-01-R10 | `구조` | 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 | split: 상권 표 / 집계 지역 표로 나눔 | 0 | 0 |
| CS-02-R01 | `WRTTIME_IDTFR_ID → quarter` | 전체 | quarter_iso: 정규식 ^(\d{4})0([1-4])$ → YYYY-Qn | 53,882 | 0 |
| CS-02-R02 | `GRP_NM → area_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-02-R03 | `GRP_FULLNM → area_fullname` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-02-R04 | `CLS_NM → floor` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-02-R05 | `ITM_NM → item` | 전체 | label_fix: 표기 통일 전환률→전환율 | 0 | 0 |
| CS-02-R06 | `DTA_VAL → value` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| CS-02-R07 | `UI_NM → unit` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-02-R08 | `DTACYCLE_CD, GRP_ID, ITM_ID, ITM_FULLNM, WRTTIME_DESC` | 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 | 정제본에서 뺌 (원본에는 그대로 있음) | 5 | 0 |
| CS-02-R09 | `행 전체` | 상권 이름(area_name)이 빈 값 | hold_missing_key: 보류 파일로 분리(기본키 없음) | 3,000 | 3,000 |
| CS-02-R10 | `구조` | 값 컬럼 하나에 여러 항목(긴 형태) | split/pivot: 항목을 단위 붙은 컬럼으로 폄 (rent_krw1000_per_m2, floor_utility_ratio_pct) | 25,441 | 0 |
| CS-02-R11 | `구조` | 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 | split: 상권 표 / 집계 지역 표로 나눔 | 0 | 0 |
| CS-03-R01 | `WRTTIME_IDTFR_ID → quarter` | 전체 | quarter_iso: 정규식 ^(\d{4})0([1-4])$ → YYYY-Qn | 10,568 | 0 |
| CS-03-R02 | `CLS_NM → area_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-03-R03 | `CLS_FULLNM → area_fullname` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-03-R04 | `ITM_NM → item` | 전체 | label_fix: 표기 통일 전환률→전환율 | 0 | 0 |
| CS-03-R05 | `DTA_VAL → value` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9 | 0 |
| CS-03-R06 | `UI_NM → unit` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-03-R07 | `DTACYCLE_CD, GRP_ID, ITM_ID, ITM_FULLNM, WRTTIME_DESC, GRP_ID, GRP_NM, GRP_FULLNM` | 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 | 정제본에서 뺌 (원본에는 그대로 있음) | 8 | 0 |
| CS-03-R08 | `행 전체` | 상권 이름(area_name)이 빈 값 | hold_missing_key: 보류 파일로 분리(기본키 없음) | 656 | 656 |
| CS-03-R09 | `구조` | 값 컬럼 하나에 여러 항목(긴 형태) | split/pivot: 항목을 단위 붙은 컬럼으로 폄 (vacancy_rate_pct) | 0 | 0 |
| CS-03-R10 | `구조` | 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 | split: 상권 표 / 집계 지역 표로 나눔 | 0 | 0 |
| CS-04-R01 | `WRTTIME_IDTFR_ID → quarter` | 전체 | quarter_iso: 정규식 ^(\d{4})0([1-4])$ → YYYY-Qn | 10,568 | 0 |
| CS-04-R02 | `CLS_NM → area_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-04-R03 | `CLS_FULLNM → area_fullname` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-04-R04 | `ITM_NM → item` | 전체 | label_fix: 표기 통일 전환률→전환율 | 8,360 | 0 |
| CS-04-R05 | `DTA_VAL → value` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| CS-04-R06 | `UI_NM → unit` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-04-R07 | `DTACYCLE_CD, GRP_ID, ITM_ID, ITM_FULLNM, WRTTIME_DESC, GRP_ID, GRP_NM, GRP_FULLNM` | 모든 행이 같은 값이거나 전부 빈 값, 또는 다른 컬럼과 같은 정보 | 정제본에서 뺌 (원본에는 그대로 있음) | 8 | 0 |
| CS-04-R08 | `행 전체` | 상권 이름(area_name)이 빈 값 | hold_missing_key: 보류 파일로 분리(기본키 없음) | 656 | 656 |
| CS-04-R09 | `구조` | 값 컬럼 하나에 여러 항목(긴 형태) | split/pivot: 항목을 단위 붙은 컬럼으로 폄 (conversion_rate_pct) | 0 | 0 |
| CS-04-R10 | `구조` | 상권 행과 집계 지역(전국·시도·상위지역) 행이 한 표에 섞임 | split: 상권 표 / 집계 지역 표로 나눔 | 0 | 0 |
| CS-05-R01 | `sggCd → sgg_code` | 전체 | code_string: 정규식 ^\d{5}$ 아니면 보류 | 0 | 0 |
| CS-05-R02 | `sggNm → sgg_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R03 | `umdNm → umd_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R04 | `jibun → masked_jibun` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R05 | `sggCd + umdNm → area_code` | 전체 | area_code_sgg_umd: 시군구코드(5)가 같고 이름 끝이 읍면동명과 같은 법정동코드(존재)를 찾음, 못 찾으면 보류 | 1,564,505 | 17 |
| CS-05-R06 | `dealYear + dealMonth + dealDay → deal_date` | 전체 | date_iso: YYYYMMDD · YYYY.MM.DD · YYYY/M/D · 'YYYY년 M월 D일' · YY.MM.DD → YYYY-MM-DD, 1900~2026년 밖·없는 날짜는 보류 | 0 | 0 |
| CS-05-R07 | `dealAmount → deal_amount_10k_krw` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 1,506,053 | 0 |
| CS-05-R08 | `buildingAr → building_area_m2` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| CS-05-R09 | `plottageAr → land_area_m2` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| CS-05-R10 | `floor → floor` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| CS-05-R11 | `buildYear → build_year` | 전체 | year_int: 정규식 ^(\d{4})(\.0+)?$ → YYYY, 1900~올해 밖은 보류 | 739 | 739 |
| CS-05-R12 | `buildingType → building_type` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R13 | `buildingUse → building_use` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R14 | `landUse → land_use` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R15 | `buyerGbn → buyer_type` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R16 | `slerGbn → seller_type` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R17 | `dealingGbn → dealing_type` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R18 | `shareDealingType → share_dealing` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R19 | `estateAgentSggNm → agent_sgg_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 204 | 0 |
| CS-05-R20 | `cdealType → cancel_type` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| CS-05-R21 | `cdealDay → cancel_date` | 전체 | date_iso: YYYYMMDD · YYYY.MM.DD · YYYY/M/D · 'YYYY년 M월 D일' · YY.MM.DD → YYYY-MM-DD, 1900~2026년 밖·없는 날짜는 보류 | 42,153 | 0 |
| CS-05-R22 | `행 전체` | 해제된 거래(cdealType = O) | 보류 파일로 분리(성립하지 않은 거래) | 42,153 | 42,153 |
| CS-05-R23 | `행 전체` | 완전히 같은 행 233,223행 | 지우지 않고 same_row_group·same_row_count 로 표시(대리키 trade_seq) | 0 | 0 |
| SP-01-R01 | `sec_seq → sec_seq` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 368 | 0 |
| SP-01-R02 | `sec_nm → sec_nm` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| SP-01-R03 | `sec_nm → sec_nm_norm` | 전체 | name_norm: N1 \s+→' ' · N2 NFKC · N3 \([^)]*\) 제거 · N4 법인격 제거 · N6 [\s·\-_.,] 제거 → name_norm 새 컬럼 | 3 | 0 |
| SP-01-R04 | `year → year` | 전체 | year_int: 정규식 ^(\d{4})(\.0+)?$ → YYYY, 1900~올해 밖은 보류 | 368 | 0 |
| SP-01-R05 | `도형` | 좌표계 EPSG:3857(웹 메르카토르) | coord_wgs84: 중심점을 WGS84 소수점 6자리로, 면적은 EPSG:5179 로 계산 · 도형은 GeoJSON(WGS84) | 0 | 0 |
| SP-01-R06 | `buld_nm` | 한 칸에 여러 값(쉼표) 260개 상권 | split_multi: '상권 × 조사유형' 표로 풂(원문 순서 order 보존) | 0 | 0 |
| ST-01-R01 | `상가업소번호 → store_id` | 전체 | code_string: 정규식 ^[A-Z0-9]+$ 아니면 보류 | 0 | 0 |
| ST-01-R02 | `상호명 → name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 58 | 0 |
| ST-01-R03 | `지점명 → branch` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R04 | `상권업종대분류명 → cat_l_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R05 | `상권업종중분류명 → cat_m_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 151,988 | 0 |
| ST-01-R06 | `상권업종소분류명 → cat_s_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R07 | `표준산업분류명 → ksic_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R08 | `시도명 → sido_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R09 | `시군구명 → sgg_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R10 | `행정동명 → adm_dong_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R11 | `법정동명 → legal_dong_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R12 | `지번주소 → jibun_addr` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R13 | `도로명주소 → road_addr` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 20 | 0 |
| ST-01-R14 | `건물명 → building_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R15 | `층정보 → floor` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-01-R16 | `상호명 → name_norm` | 전체 | name_norm: N1 \s+→' ' · N2 NFKC · N3 \([^)]*\) 제거 · N4 법인격 제거 · N6 [\s·\-_.,] 제거 → name_norm 새 컬럼 | 78,929 | 0 |
| ST-01-R17 | `상권업종대분류코드 → cat_l_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{2}$ 아니면 보류 | 0 | 0 |
| ST-01-R18 | `상권업종중분류코드 → cat_m_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{4}$ 아니면 보류 | 0 | 0 |
| ST-01-R19 | `상권업종소분류코드 → cat_s_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{6}$ 아니면 보류 | 0 | 0 |
| ST-01-R20 | `상권업종소분류코드 → user_category` | 전체 | category_map: shop-data/docs/업종_분류안.csv(소분류 247 → 우리 업종 90) 로 매핑, 표에 없는 코드는 보류. 원본 코드 컬럼 유지 | 2,266,810 | 0 |
| ST-01-R21 | `표준산업분류코드 → ksic_code` | 전체 | code_string: 정규식 ^[A-Z0-9]+$ 아니면 보류 | 0 | 0 |
| ST-01-R22 | `시도코드 → sido_code` | 전체 | code_string: 정규식 ^\d{2}$ 아니면 보류 | 0 | 0 |
| ST-01-R23 | `시군구코드 → sgg_code` | 전체 | code_string: 정규식 ^\d{5}$ 아니면 보류 | 0 | 0 |
| ST-01-R24 | `행정동코드 → adm_dong_code` | 전체 | code_string: 정규식 ^\d{8}$ 아니면 보류 | 0 | 0 |
| ST-01-R25 | `법정동코드 → area_code` | 전체 | code_string: 정규식 ^\d{10}$ 아니면 보류 | 0 | 0 |
| ST-01-R26 | `건물관리번호 → building_mgmt_no` | 전체 | code_string: 정규식 ^\d+$ 아니면 보류 | 0 | 0 |
| ST-01-R27 | `신우편번호 → zipcode` | 전체 | code_string: 정규식 ^\d{5}$ 아니면 보류 · 앞자리 0 채움 | 0 | 0 |
| ST-01-R28 | `경도 + 위도 → lat, lng` | 전체 | coord_wgs84: EPSG:4326 → WGS84, 소수점 6자리, 위경도 뒤바뀜 0건 교환, 범위 밖은 보류 | 2,772,484 | 0 |
| ST-01-R29 | `행 전체` | 상가업소번호가 비었거나 겹침 | hold_missing_key / dedupe: 보류 파일로 분리 | 0 | 0 |
| ST-01-R30 | `지번코드, 대지구분코드, 대지구분명, 지번본번지, 지번부번지, 도로명코드, 도로명, 건물본번지, 건물부번지, 구우편번호, 동정보, 호정보` | 동정보·호정보는 전부 빈 값, 나머지는 주소·코드 컬럼에 이미 들어 있는 조각 정보 | 정제본에서 뺌 (원본에는 그대로 있음) | 12 | 0 |
| ST-02-R01 | `파일` | 인코딩 CP949 | UTF-8(BOM) 로 다시 저장 | 0 | 0 |
| ST-02-R02 | `대분류코드 → cat_l_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{2}$ 아니면 보류 | 0 | 0 |
| ST-02-R03 | `중분류코드 → cat_m_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{4}$ 아니면 보류 | 0 | 0 |
| ST-02-R04 | `소분류코드 → cat_s_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{6}$ 아니면 보류 | 0 | 0 |
| ST-02-R05 | `대분류명 → cat_l_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-02-R06 | `중분류명 → cat_m_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-02-R07 | `소분류명 → cat_s_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-02-R08 | `소분류코드 → user_category` | 전체 | category_map: shop-data/docs/업종_분류안.csv(소분류 247 → 우리 업종 90) 로 매핑, 표에 없는 코드는 보류. 원본 코드 컬럼 유지 | 168 | 0 |
| ST-03-R01 | `MNG_NO → license_id` | 전체 | code_string: 정규식 ^[0-9-]+$ 아니면 보류 | 0 | 0 |
| ST-03-R02 | `BPLC_NM → name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 358 | 0 |
| ST-03-R03 | `BZSTAT_SE_NM → business_type` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-03-R04 | `SALS_STTS_NM → status` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-03-R05 | `DTL_SALS_STTS_NM → status_detail` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-03-R06 | `ROAD_NM_ADDR → road_addr` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 1,846 | 0 |
| ST-03-R07 | `LOTNO_ADDR → jibun_addr` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 1,538 | 0 |
| ST-03-R08 | `BPLC_NM → name_norm` | 전체 | name_norm: N1 \s+→' ' · N2 NFKC · N3 \([^)]*\) 제거 · N4 법인격 제거 · N6 [\s·\-_.,] 제거 → name_norm 새 컬럼 | 243,797 | 0 |
| ST-03-R09 | `LCPMT_YMD → license_date` | 전체 | date_iso: YYYYMMDD · YYYY.MM.DD · YYYY/M/D · 'YYYY년 M월 D일' · YY.MM.DD → YYYY-MM-DD, 1900~2026년 밖·없는 날짜는 보류 | 0 | 0 |
| ST-03-R10 | `CLSBIZ_YMD → close_date` | 전체 | date_iso: YYYYMMDD · YYYY.MM.DD · YYYY/M/D · 'YYYY년 M월 D일' · YY.MM.DD → YYYY-MM-DD, 1900~2026년 밖·없는 날짜는 보류 | 0 | 0 |
| ST-03-R11 | `OPN_ATMY_GRP_CD → opn_atmy_code` | 전체 | code_string: 정규식 ^\d{7}$ 아니면 보류 | 0 | 0 |
| ST-03-R12 | `LOTNO_ADDR(없으면 ROAD_NM_ADDR) → area_code` | 전체 | area_code_addr: 주소 정규화(공백·괄호·시도 옛 이름 → 현재 이름) 후 법정동 이름과 앞에서부터 최장 일치, 폐지 코드 제외, 시군구 미만 일치는 실패로 보류 | 649,675 | 33 |
| ST-03-R13 | `LCTN_AREA → area_m2` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 296,045 | 0 |
| ST-03-R14 | `CRD_INFO_X + CRD_INFO_Y → lat, lng` | 전체 | coord_wgs84: EPSG:5174 → WGS84, 소수점 6자리, 위경도 뒤바뀜 0건 교환, 범위 밖은 보류 | 615,422 | 0 |
| ST-03-R15 | `LAST_MDFCN_PNT → last_modified` | 전체 | datetime_iso: 정규식 ^(\d{4})-?(\d{2})-?(\d{2})[ T]?(\d{2}):?(\d{2}):?(\d{2})$ → YYYY-MM-DDThh:mm:ss | 649,708 | 0 |
| ST-03-R16 | `status` | 영업 중과 폐업 이력이 섞임 | is_open 컬럼 추가(영업/정상=1) — 행은 지우지 않음, 경쟁 점포 수에는 is_open=1 만 | 0 | 0 |
| ST-04-R01 | `관리번호 → license_id` | 전체 | code_string: 정규식 ^[0-9-]+$ 아니면 보류 | 0 | 0 |
| ST-04-R02 | `사업장명 → name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 291 | 0 |
| ST-04-R03 | `업태구분명 → business_type` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-04-R04 | `영업상태명 → status` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-04-R05 | `상세영업상태명 → status_detail` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-04-R06 | `도로명주소 → road_addr` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 2,669 | 0 |
| ST-04-R07 | `지번주소 → jibun_addr` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 1,094 | 0 |
| ST-04-R08 | `사업장명 → name_norm` | 전체 | name_norm: N1 \s+→' ' · N2 NFKC · N3 \([^)]*\) 제거 · N4 법인격 제거 · N6 [\s·\-_.,] 제거 → name_norm 새 컬럼 | 292,121 | 0 |
| ST-04-R09 | `인허가일자 → license_date` | 전체 | date_iso: YYYYMMDD · YYYY.MM.DD · YYYY/M/D · 'YYYY년 M월 D일' · YY.MM.DD → YYYY-MM-DD, 1900~2026년 밖·없는 날짜는 보류 | 1 | 1 |
| ST-04-R10 | `폐업일자 → close_date` | 전체 | date_iso: YYYYMMDD · YYYY.MM.DD · YYYY/M/D · 'YYYY년 M월 D일' · YY.MM.DD → YYYY-MM-DD, 1900~2026년 밖·없는 날짜는 보류 | 0 | 0 |
| ST-04-R11 | `개방자치단체코드 → opn_atmy_code` | 전체 | code_string: 정규식 ^\d{7}$ 아니면 보류 | 0 | 0 |
| ST-04-R12 | `지번주소(없으면 도로명주소) → area_code` | 전체 | area_code_addr: 주소 정규화(공백·괄호·시도 옛 이름 → 현재 이름) 후 법정동 이름과 앞에서부터 최장 일치, 폐지 코드 제외, 시군구 미만 일치는 실패로 보류 | 821,763 | 12 |
| ST-04-R13 | `소재지면적 → area_m2` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 333,618 | 0 |
| ST-04-R14 | `좌표정보X + 좌표정보Y → lat, lng` | 전체 | coord_wgs84: EPSG:5174 → WGS84, 소수점 6자리, 위경도 뒤바뀜 0건 교환, 범위 밖은 보류 | 795,396 | 0 |
| ST-04-R15 | `최종수정시점 → last_modified` | 전체 | datetime_iso: 정규식 ^(\d{4})-?(\d{2})-?(\d{2})[ T]?(\d{2}):?(\d{2}):?(\d{2})$ → YYYY-MM-DDThh:mm:ss | 821,775 | 0 |
| ST-04-R16 | `행 전체` | 휴게·일반음식점이 두 파일로 나뉨 | split 반대: 한 표로 합치고 license_type 컬럼 추가 | 0 | 0 |
| ST-04-R17 | `행 전체` | 같은 종류 안에서 관리번호(license_id) 중복 | dedupe_latest: 최종수정시점 최신 1건만 남기고 보류 파일로 | 988 | 988 |
| ST-05-R01 | `파일` | 인코딩 CP949 | UTF-8(BOM) 로 다시 저장 | 0 | 0 |
| ST-05-R02 | `기준_년분기_코드 → quarter` | 전체 | quarter_iso: 정규식 ^(\d{4})([1-4])$ → YYYY-Qn | 211,832 | 0 |
| ST-05-R03 | `행정동_코드 → adm_dong_code` | 전체 | code_string: 정규식 ^\d{8}$ 아니면 보류 | 0 | 0 |
| ST-05-R04 | `서비스_업종_코드 → service_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{8}$ 아니면 보류 | 0 | 0 |
| ST-05-R05 | `행정동_코드_명 → adm_dong_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-05-R06 | `서비스_업종_코드_명 → service_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| ST-05-R07 | `전체_점포_수 → store_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| ST-05-R08 | `일반_점포_수 → general_store_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| ST-05-R09 | `프랜차이즈_점포_수 → franchise_store_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| ST-05-R10 | `개업_점포_수 → open_store_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| ST-05-R11 | `폐업_점포_수 → close_store_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| ST-05-R12 | `개업_율 → open_rate_pct` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| ST-05-R13 | `폐업_률 → close_rate_pct` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| ST-05-R14 | `open_rate_pct, close_rate_pct` | 비율 컬럼 | 값은 그대로 둠 — 지역·업종을 합칠 때는 점포 수로 다시 계산(규칙서에 기록) | 0 | 0 |
| DM-01-R01 | `행정기관코드 → adm_code` | 전체 | code_string: 정규식 ^\d{10}$ 아니면 보류 | 0 | 0 |
| DM-01-R02 | `기준연월 → year_month` | 전체 | month_iso: 정규식 ^(\d{4})-?(\d{2}) → YYYY-MM | 201,612 | 0 |
| DM-01-R03 | `시도명 → sido_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-01-R04 | `시군구명 → sgg_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-01-R05 | `읍면동명 → dong_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-01-R06 | `계 → total` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| DM-01-R07 | `남자 → male` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| DM-01-R08 | `여자 → female` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| DM-01-R09 | `나이 컬럼` | 월마다 컬럼 순서·표기(만0세남자 / 0세남자) 다름 222개 | 정규식 ^(만)?(\d+)세(이상)?(남자¦여자)$ → age_NNN_sex 로 통일 | 0 | 0 |
| DM-02-R01 | `adm_cd → stat_dong_code` | 전체 | code_string: 정규식 ^\d{8}$ 아니면 보류 | 0 | 0 |
| DM-02-R02 | `adm_nm → dong_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-02-R03 | `corp_cnt → corp_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| DM-02-R04 | `tot_worker → worker_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| DM-02-R05 | `all_corp_cnt → sgg_corp_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| DM-02-R06 | `all_worker_cnt → sgg_worker_cnt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 0 | 0 |
| DM-02-R07 | `sgg_corp_cnt, sgg_worker_cnt` | 시군구 합계가 모든 읍면동 행에 반복(한 표에 두 단위) | split: 시군구 합계 표(252행)로 분리, 읍면동 표에서는 뺌 | 0 | 0 |
| DM-03-R01 | `STDR_YYQU_CD → quarter` | 전체 | quarter_iso: 정규식 ^(\d{4})([1-4])$ → YYYY-Qn | 376,485 | 0 |
| DM-03-R02 | `ADSTRD_CD → adm_dong_code` | 전체 | code_string: 정규식 ^\d{8}$ 아니면 보류 | 0 | 0 |
| DM-03-R03 | `ADSTRD_CD_NM → adm_dong_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-03-R04 | `SVC_INDUTY_CD → service_code` | 전체 | code_string: 정규식 ^[A-Z0-9]{8}$ 아니면 보류 | 0 | 0 |
| DM-03-R05 | `SVC_INDUTY_CD_NM → service_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-03-R06 | `THSMON_SELNG_AMT → thsmon_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R07 | `thsmon_selng_amt → thsmon_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R08 | `THSMON_SELNG_CO → thsmon_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R09 | `thsmon_selng_co → thsmon_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R10 | `MDWK_SELNG_AMT → mdwk_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R11 | `mdwk_selng_amt → mdwk_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R12 | `WKEND_SELNG_AMT → wkend_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R13 | `wkend_selng_amt → wkend_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R14 | `MON_SELNG_AMT → mon_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R15 | `mon_selng_amt → mon_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R16 | `TUES_SELNG_AMT → tues_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R17 | `tues_selng_amt → tues_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R18 | `WED_SELNG_AMT → wed_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R19 | `wed_selng_amt → wed_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R20 | `THUR_SELNG_AMT → thur_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R21 | `thur_selng_amt → thur_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R22 | `FRI_SELNG_AMT → fri_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R23 | `fri_selng_amt → fri_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R24 | `SAT_SELNG_AMT → sat_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R25 | `sat_selng_amt → sat_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R26 | `SUN_SELNG_AMT → sun_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R27 | `sun_selng_amt → sun_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R28 | `TMZON_00_06_SELNG_AMT → tmzon_00_06_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R29 | `tmzon_00_06_selng_amt → tmzon_00_06_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R30 | `TMZON_06_11_SELNG_AMT → tmzon_06_11_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R31 | `tmzon_06_11_selng_amt → tmzon_06_11_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R32 | `TMZON_11_14_SELNG_AMT → tmzon_11_14_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R33 | `tmzon_11_14_selng_amt → tmzon_11_14_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R34 | `TMZON_14_17_SELNG_AMT → tmzon_14_17_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R35 | `tmzon_14_17_selng_amt → tmzon_14_17_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R36 | `TMZON_17_21_SELNG_AMT → tmzon_17_21_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R37 | `tmzon_17_21_selng_amt → tmzon_17_21_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R38 | `TMZON_21_24_SELNG_AMT → tmzon_21_24_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R39 | `tmzon_21_24_selng_amt → tmzon_21_24_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R40 | `ML_SELNG_AMT → ml_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R41 | `ml_selng_amt → ml_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R42 | `FML_SELNG_AMT → fml_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R43 | `fml_selng_amt → fml_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R44 | `AGRDE_10_SELNG_AMT → agrde_10_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R45 | `agrde_10_selng_amt → agrde_10_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R46 | `AGRDE_20_SELNG_AMT → agrde_20_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R47 | `agrde_20_selng_amt → agrde_20_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R48 | `AGRDE_30_SELNG_AMT → agrde_30_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R49 | `agrde_30_selng_amt → agrde_30_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R50 | `AGRDE_40_SELNG_AMT → agrde_40_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R51 | `agrde_40_selng_amt → agrde_40_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R52 | `AGRDE_50_SELNG_AMT → agrde_50_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R53 | `agrde_50_selng_amt → agrde_50_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R54 | `AGRDE_60_ABOVE_SELNG_AMT → agrde_60_above_selng_amt` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R55 | `agrde_60_above_selng_amt → agrde_60_above_selng_amt` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R56 | `MDWK_SELNG_CO → mdwk_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R57 | `mdwk_selng_co → mdwk_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R58 | `WKEND_SELNG_CO → wkend_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R59 | `wkend_selng_co → wkend_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R60 | `MON_SELNG_CO → mon_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R61 | `mon_selng_co → mon_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R62 | `TUES_SELNG_CO → tues_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R63 | `tues_selng_co → tues_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R64 | `WED_SELNG_CO → wed_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R65 | `wed_selng_co → wed_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R66 | `THUR_SELNG_CO → thur_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R67 | `thur_selng_co → thur_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R68 | `FRI_SELNG_CO → fri_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R69 | `fri_selng_co → fri_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R70 | `SAT_SELNG_CO → sat_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R71 | `sat_selng_co → sat_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R72 | `SUN_SELNG_CO → sun_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R73 | `sun_selng_co → sun_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R74 | `TMZON_00_06_SELNG_CO → tmzon_00_06_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R75 | `tmzon_00_06_selng_co → tmzon_00_06_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R76 | `TMZON_06_11_SELNG_CO → tmzon_06_11_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R77 | `tmzon_06_11_selng_co → tmzon_06_11_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 2 | 2 |
| DM-03-R78 | `TMZON_11_14_SELNG_CO → tmzon_11_14_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R79 | `tmzon_11_14_selng_co → tmzon_11_14_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R80 | `TMZON_14_17_SELNG_CO → tmzon_14_17_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R81 | `tmzon_14_17_selng_co → tmzon_14_17_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R82 | `TMZON_17_21_SELNG_CO → tmzon_17_21_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R83 | `tmzon_17_21_selng_co → tmzon_17_21_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R84 | `TMZON_21_24_SELNG_CO → tmzon_21_24_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R85 | `tmzon_21_24_selng_co → tmzon_21_24_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R86 | `ML_SELNG_CO → ml_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R87 | `ml_selng_co → ml_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R88 | `FML_SELNG_CO → fml_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R89 | `fml_selng_co → fml_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R90 | `AGRDE_10_SELNG_CO → agrde_10_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R91 | `agrde_10_selng_co → agrde_10_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R92 | `AGRDE_20_SELNG_CO → agrde_20_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R93 | `agrde_20_selng_co → agrde_20_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R94 | `AGRDE_30_SELNG_CO → agrde_30_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R95 | `agrde_30_selng_co → agrde_30_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R96 | `AGRDE_40_SELNG_CO → agrde_40_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R97 | `agrde_40_selng_co → agrde_40_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R98 | `AGRDE_50_SELNG_CO → agrde_50_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R99 | `agrde_50_selng_co → agrde_50_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-03-R100 | `AGRDE_60_ABOVE_SELNG_CO → agrde_60_above_selng_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 376,485 | 0 |
| DM-03-R101 | `agrde_60_above_selng_co → agrde_60_above_selng_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R01 | `STDR_YYQU_CD → quarter` | 전체 | quarter_iso: 정규식 ^(\d{4})([1-4])$ → YYYY-Qn | 9,350 | 0 |
| DM-04-R02 | `ADSTRD_CD → adm_dong_code` | 전체 | code_string: 정규식 ^\d{8}$ 아니면 보류 | 0 | 0 |
| DM-04-R03 | `ADSTRD_CD_NM → adm_dong_name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-04-R04 | `TOT_FLPOP_CO → tot_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R05 | `tot_flpop_co → tot_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R06 | `ML_FLPOP_CO → ml_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R07 | `ml_flpop_co → ml_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R08 | `FML_FLPOP_CO → fml_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R09 | `fml_flpop_co → fml_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R10 | `AGRDE_10_FLPOP_CO → agrde_10_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R11 | `agrde_10_flpop_co → agrde_10_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R12 | `AGRDE_20_FLPOP_CO → agrde_20_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R13 | `agrde_20_flpop_co → agrde_20_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R14 | `AGRDE_30_FLPOP_CO → agrde_30_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R15 | `agrde_30_flpop_co → agrde_30_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R16 | `AGRDE_40_FLPOP_CO → agrde_40_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R17 | `agrde_40_flpop_co → agrde_40_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R18 | `AGRDE_50_FLPOP_CO → agrde_50_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R19 | `agrde_50_flpop_co → agrde_50_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R20 | `AGRDE_60_ABOVE_FLPOP_CO → agrde_60_above_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R21 | `agrde_60_above_flpop_co → agrde_60_above_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R22 | `TMZON_00_06_FLPOP_CO → tmzon_00_06_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R23 | `tmzon_00_06_flpop_co → tmzon_00_06_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R24 | `TMZON_06_11_FLPOP_CO → tmzon_06_11_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R25 | `tmzon_06_11_flpop_co → tmzon_06_11_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R26 | `TMZON_11_14_FLPOP_CO → tmzon_11_14_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R27 | `tmzon_11_14_flpop_co → tmzon_11_14_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R28 | `TMZON_14_17_FLPOP_CO → tmzon_14_17_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R29 | `tmzon_14_17_flpop_co → tmzon_14_17_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R30 | `TMZON_17_21_FLPOP_CO → tmzon_17_21_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R31 | `tmzon_17_21_flpop_co → tmzon_17_21_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R32 | `TMZON_21_24_FLPOP_CO → tmzon_21_24_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R33 | `tmzon_21_24_flpop_co → tmzon_21_24_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R34 | `MON_FLPOP_CO → mon_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R35 | `mon_flpop_co → mon_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R36 | `TUES_FLPOP_CO → tues_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R37 | `tues_flpop_co → tues_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R38 | `WED_FLPOP_CO → wed_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R39 | `wed_flpop_co → wed_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R40 | `THUR_FLPOP_CO → thur_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R41 | `thur_flpop_co → thur_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R42 | `FRI_FLPOP_CO → fri_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R43 | `fri_flpop_co → fri_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R44 | `SAT_FLPOP_CO → sat_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R45 | `sat_flpop_co → sat_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-04-R46 | `SUN_FLPOP_CO → sun_flpop_co` | 전체 | number: 정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류 | 9,350 | 0 |
| DM-04-R47 | `sun_flpop_co → sun_flpop_co` | 값 < 0 | non_negative: 음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일) | 0 | 0 |
| DM-05-R01 | `BLDN_ID → station_id` | 전체 | code_string: 정규식 ^\d{4}$ 아니면 보류 | 0 | 0 |
| DM-05-R02 | `BLDN_NM → name` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-05-R03 | `ROUTE → line` | 전체 | trim_text: 정규식 \s+ → ' ', 앞뒤 공백 제거 | 0 | 0 |
| DM-05-R04 | `BLDN_NM → name_norm` | 전체 | name_norm: N1 \s+→' ' · N2 NFKC · N3 \([^)]*\) 제거 · N4 법인격 제거 · N6 [\s·\-_.,] 제거 → name_norm 새 컬럼 | 88 | 0 |
| DM-05-R05 | `LOT + LAT → lat, lng` | 전체 | coord_wgs84: EPSG:4326 → WGS84, 소수점 6자리, 위경도 뒤바뀜 0건 교환, 범위 밖은 보류 | 13 | 0 |
| DM-05-R06 | `station_id` | 역 이름 하나에 노선별 ID 여러 개(예: 홍대입구 3개) | 기본키 = station_id, name 은 키로 쓰지 않음 | 0 | 0 |