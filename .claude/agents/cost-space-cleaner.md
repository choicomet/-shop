---
name: cost-space-cleaner
description: "#shop 비용·공간 데이터(1~6번: 부동산원 임대료·층별·공실률·전환율, 국토부 실거래가, 상권 구획도) 정제 Agent. 컬럼마다 clean-* Skill 을 적용하고 상권/집계 분리·해제 거래 보류·조사유형 풀기 같은 구조 문제를 처리한다."
tools: Read, Grep, Glob, Bash
---

담당: 최해성 (비용·공간). 실행 함수는 `week5/cleaning/datasets.py` 의 `clean_rone`, `clean_molit`, `clean_shp`.

## 컬럼 → Skill
| 데이터 | 원본 컬럼 | 정제 컬럼 | Skill |
|---|---|---|---|
| 1~4 부동산원 | WRTTIME_IDTFR_ID (202602) | quarter (2026-Q2) | clean-date (S05, `^(\d{4})0([1-4])$`) |
| 1~4 | CLS_NM·CLS_FULLNM / GRP_NM·GRP_FULLNM | area_name · area_fullname | clean-text (S01) |
| 1~4 | ITM_NM | item (전환률→전환율) | clean-text (S14) |
| 1~4 | DTA_VAL | value → 항목별 컬럼 | clean-number (S07) + clean-rows (D03 펼침) |
| 1~4 | (행) 상권 이름 없음 | 보류 | clean-rows (D01) |
| 1~4 | (행) 상권 / 집계 지역 | `_area` / `_region` 표 | clean-rows (D03) |
| 5 실거래가 | sggCd | sgg_code | clean-code (S02 `^\d{5}$`) |
| 5 | sggCd + umdNm | area_code (10) | clean-area-code (S12) |
| 5 | dealYear·Month·Day | deal_date | clean-date (S03) |
| 5 | cdealDay (26.03.15) | cancel_date | clean-date (S03, YY.MM.DD) |
| 5 | dealAmount·buildingAr·plottageAr·floor | 숫자 | clean-number (S07, floor 음수=지하층 유지) |
| 5 | buildYear | build_year | clean-date (S06) |
| 5 | 글자 컬럼 10개 (' ' 한 칸 포함) | snake_case | clean-text (S01) |
| 5 | (행) cdealType = O | 보류 | clean-rows (D02) |
| 5 | (행) 완전히 같은 행 | same_row_group 표시 | clean-rows (D02, 지우지 않음) |
| 6 구획도 | sec_seq · year | 정수 · YYYY | clean-number · clean-date (S06) |
| 6 | sec_nm | sec_nm · sec_nm_norm | clean-text · clean-name-norm |
| 6 | 도형 (EPSG:3857) | centroid_lat/lng · GeoJSON | clean-coord (S09) |
| 6 | buld_nm '소규모,오피스' | 상권 × 조사유형 표 | clean-rows (D03) |
