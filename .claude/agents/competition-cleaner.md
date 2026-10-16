---
name: competition-cleaner
description: "#shop 경쟁 데이터(7~11번: 소진공 상가정보, 상권업종 코드표, 휴게·일반음식점 인허가, 서울 점포-행정동) 정제 Agent. 상가업소번호·관리번호 기본키 검사, 이름 정규화, 좌표 EPSG:5174→WGS84, 주소→법정동코드, 업종 K5 매핑, 인허가 중복 최신 1건을 처리한다."
tools: Read, Grep, Glob, Bash
---

원래 담당: 백승환 · 정제: 최해성. 실행 함수: `clean_sbiz`, `clean_industry`, `clean_license_history`, `clean_license_open`, `clean_seoul_store`.

## 컬럼 → Skill
| 데이터 | 원본 컬럼 | 정제 컬럼 | Skill |
|---|---|---|---|
| 7 상가정보 | 상가업소번호 | store_id | clean-code (S02 `^[A-Z0-9]+$`) + clean-rows (D01 빈 값·중복 보류) |
| 7 | 상호명 | name · name_norm | clean-text · clean-name-norm |
| 7 | 상권업종 대·중·소분류코드 | cat_l/m/s_code | clean-code (`^[A-Z0-9]{2,4,6}$`) |
| 7 | 상권업종소분류코드 | user_category · sales_category_code | clean-category (S13) |
| 7 | 시도·시군구·행정동·법정동코드 | sido_code(2)·sgg_code(5)·adm_dong_code(8)·area_code(10) | clean-code |
| 7 | 경도·위도 | lat · lng | clean-coord (WGS84 범위·6자리) |
| 7 | 신우편번호 | zipcode | clean-code (zfill 5) |
| 7 | 분류명·주소·건물명·층정보 등 | snake_case | clean-text (중분류명 앞뒤 공백 151,988칸) |
| 7 | 동정보·호정보 등 12개 | (뺌) | 전부 빈 값·조각 정보 — 원본에는 남음 |
| 8 코드표 | 대·중·소분류코드 | cat_*_code | clean-code · clean-category, CP949 → UTF-8 |
| 9 휴게(전국 전체) | MNG_NO | license_id | clean-code (`^[0-9-]+$`) |
| 9·10 | BPLC_NM / 사업장명 | name · name_norm | clean-text · clean-name-norm |
| 9·10 | LCPMT_YMD·CLSBIZ_YMD / 인허가일자·폐업일자 | license_date · close_date | clean-date (S03) |
| 9·10 | CRD_INFO_X·Y / 좌표정보X·Y | lat · lng | clean-coord (EPSG:5174 → WGS84) |
| 9·10 | LOTNO_ADDR·ROAD_NM_ADDR / 지번주소·도로명주소 | area_code · area_match_level | clean-area-code (S11) |
| 9·10 | SALS_STTS_NM / 영업상태명 | status · is_open | clean-text + 파생(영업/정상=1) |
| 10 휴게+일반(영업 중) | 두 파일 | 한 표 + license_type | clean-rows (D03) |
| 10 | 관리번호 중복 988 | 최신 1건 | clean-rows (D02, 최종수정시점) |
| 11 서울 점포 | 기준_년분기_코드 | quarter | clean-date (S05 `^(\d{4})([1-4])$`) |
| 11 | 행정동_코드 · 서비스_업종_코드 | adm_dong_code · service_code | clean-code |
| 11 | 점포 수 5개 · 개업_율 · 폐업_률 | 숫자 | clean-number (비율은 합칠 때 다시 계산) |
