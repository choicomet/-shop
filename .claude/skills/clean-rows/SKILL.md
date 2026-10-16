---
name: clean-rows
description: "#shop 5장 정제 — 행 단위 처리. 기본키가 빈 행 보류(D01), 기본키 중복은 기준 시각 최신 1건만 남기고 나머지 보류(D02), 한 칸의 여러 값·한 표에 섞인 두 단위를 나누는 구조 정리(D03). 지운 행은 모두 data/review/ 에 남기고 '원본 = 정제 + 보류' 를 확인한다."
---

# clean-rows — 행·구조 처리 (D01 · D02 · D03)

## D01 hold_missing_key — 기본키 빈 행 보류
- 부동산원 임대동향: 상권 이름이 빈 예전 시기 행 → `data/review/0X_*_noname.csv`
- 상가정보: 상가업소번호가 비었거나 겹치는 행 → `data/review/07_sbiz_store_bad_id.csv`
- `dropna()` 를 인자 없이 쓰지 않는다 — 기준 컬럼(subset)을 반드시 지정

## D02 dedupe_latest — 중복은 '무엇이 같은가' 부터
| 데이터 | 같은 기록으로 묶는 키 | 남기는 행 |
|---|---|---|
| 인허가 영업 중 스냅샷 | license_type + 관리번호 | 최종수정시점 최신 1건 (날짜로 바꾼 뒤 정렬 → keep="last") |
| 국토부 실거래가 | (기본키 없음) | 지우지 않음 — 완전히 같은 행은 `same_row_group`·`same_row_count` 로 표시, 대리키 `trade_seq` |
| 국토부 실거래가 | cdealType = O (해제된 거래) | 성립하지 않은 거래라 보류 파일로 |

## D03 구조 정리 (교재 7가지 유형 ⑦ 구조 불일치)
- 한 표에 두 단위: 부동산원 상권/집계 지역 → 표 2개, SGIS 읍면동/시군구 합계 → 표 2개
- 한 컬럼에 여러 항목: 부동산원 층별 `DTA_VAL` → `rent_krw1000_per_m2`, `floor_utility_ratio_pct` 로 펼침
- 한 칸에 여러 값: 구획도 `buld_nm` '소규모,오피스,중대형' → '상권 × 조사유형' 표
- 두 파일로 나뉜 같은 대상: 휴게·일반음식점 → 한 표 + `license_type`

## 검증
`원본 행 수 = 정제 행 수 + 보류 행 수` (펼치거나 나눈 표는 규칙서에 전·후 행 수를 적는다).

## 코드
`week5/cleaning/datasets.py` 의 데이터셋별 함수 (행 단위 규칙은 `Run.rows()` 로 기록)
