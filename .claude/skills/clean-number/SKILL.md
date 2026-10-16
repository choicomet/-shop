---
name: clean-number
description: "#shop 5장 정제 — 금액·면적·건수·비율 컬럼을 숫자로 바꾼다. 쉼표·공백을 정규표현식 [,\\s] 로 지우고, 숫자가 아닌 값과 의미상 나올 수 없는 음수(-1 등)는 지우지 않고 보류한다. 평균·0 으로 채우지 않는다. 규칙서 S07 number · S08 non_negative."
---

# clean-number — 숫자 (S07 number · S08 non_negative)

## 규칙
1. `[,\s]` 제거 → `pd.to_numeric(errors="coerce")`
2. 숫자로 못 바꾼 값 = 보류 (그 칸만 NA, 건수 기록)
3. 정수 컬럼(건수·층·연도)은 모두 정수일 때만 Int64 로
4. **S08** 개수·금액처럼 음수가 나올 수 없는 컬럼의 음수 → 보류. 원래 값은 `data/review/*_negative.csv` 에 남긴다
   - 예외: 실거래가 `floor` 의 음수는 지하층(-1 = 지하 1층)이라 실제 값이다 → S08 을 적용하지 않는다
5. 빈 값은 그대로 빈 값 — `fillna(0)` 금지 (교재 5장: 0 명과 '모름'은 다르다)

## 비율 컬럼
서울 점포 `개업_율` · `폐업_률` 은 값은 그대로 두고, 지역·업종을 합칠 때는 점포 수로 다시 계산한다(더하지 않는다).

## 코드
`week5/cleaning/skills.py` → `number(s, integer=False)`, `non_negative(s)`
