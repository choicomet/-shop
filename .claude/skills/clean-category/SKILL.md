---
name: clean-category
description: "#shop 5장 정제 — 업종 분류(K5)를 표준화한다. 소상공인 상권업종 소분류코드(247개)를 우리 서비스 업종(90개)과 서울 매출 업종코드로 매핑해 옆 컬럼에 붙이고, 원본 코드는 그대로 둔다. 표에 없는 코드는 보류. 규칙서 S13 category_map."
---

# clean-category — 업종 분류 K5 (S13)

## 기준표
`shop-data/docs/업종_분류안.csv` (2026-10-06 사용자 확정) — `소분류코드` → `사용자_업종`(90개) · `매출_업종코드`(서울 CS 코드)

## 규칙
1. 원본 `상권업종소분류코드` 는 `cat_s_code` 로 그대로 둔다 (skos:notation 이 될 값)
2. 옆에 `user_category`(우리 서비스 업종), `sales_category_code`(서울 매출 업종코드) 를 붙인다
3. 분석 제외 소분류(구분 = 제외)는 `user_category` 가 빈 값 — 행은 지우지 않는다
4. 기준표에 없는 코드 → 보류 건수

## 서울 자료
서울 점포·매출의 `서비스_업종_코드`(서울 자체 100개·63개)는 코드끼리 바로 잇지 않는다 — 위 기준표의 `매출_업종코드` 로 연결한다.

## 코드
`week5/cleaning/skills.py` → `category_map(s)` → `(user_category, sales_category_code, 결과)`
