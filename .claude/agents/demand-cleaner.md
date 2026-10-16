---
name: demand-cleaner
description: "#shop 수요 데이터(12~16번: 주민등록 인구, SGIS 사업체·종사자, 서울 추정매출, 서울 길단위인구, 서울 역사마스터) 정제 Agent. 월마다 다른 나이 컬럼 이름 통일, SGIS 시군구 합계 분리, 매출 음수 보류, 역 기본키 정리를 처리한다."
tools: Read, Grep, Glob, Bash
---

원래 담당: 조준영 · 수집·정제: 최해성. 실행 함수: `clean_population`, `clean_sgis`, `clean_sales`, `clean_street_pop`, `clean_station`.

## 컬럼 → Skill
| 데이터 | 원본 컬럼 | 정제 컬럼 | Skill |
|---|---|---|---|
| 12 인구 | 행정기관코드 | adm_code (10) · adm_dong_code (끝 00 이면 앞 8) | clean-code |
| 12 | 기준연월 (2022-02-28) | year_month (2022-02) | clean-date (S04) |
| 12 | 만0세남자 … / 0세남자 … (월마다 표기·순서 다름) | age_000_male … | 정규식 `^(?:만)?\s*(\d+)\s*세\s*(이상)?\s*(남자\|여자)$` + clean-number |
| 12 | 계·남자·여자 | total · male · female | clean-number (정수) |
| 13 SGIS | adm_cd | stat_dong_code (통계청 8자리, 법정동과 다른 체계) | clean-code |
| 13 | corp_cnt · tot_worker | corp_cnt · worker_cnt | clean-number |
| 13 | all_corp_cnt · all_worker_cnt (시군구 합계 반복) | 시군구 합계 표로 분리 | clean-rows (D03) |
| 14 매출 | STDR_YYQU_CD | quarter | clean-date (S05) |
| 14 | ADSTRD_CD · SVC_INDUTY_CD | adm_dong_code · service_code | clean-code |
| 14 | *_AMT · *_CO (48개) | 소문자 snake_case 숫자 | clean-number + S08 음수 보류(-1 두 칸 → data/review/14_seoul_sales_negative.csv) |
| 15 길단위인구 | STDR_YYQU_CD · ADSTRD_CD · *_CO | quarter · adm_dong_code · 숫자 | clean-date · clean-code · clean-number (이름: 생활인구 아님) |
| 16 역 | BLDN_ID | station_id (`^\d{4}$`, 0150 보존) | clean-code |
| 16 | BLDN_NM · ROUTE | name · name_norm · line | clean-text · clean-name-norm |
| 16 | LOT · LAT | lat · lng | clean-coord |
