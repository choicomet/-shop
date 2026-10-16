---
name: shop-cleaning-orchestrator
description: "#shop 5장 정제 총괄 Agent. 4-2 점검 결과(data/check/)를 읽고 데이터셋 16종을 분야별 정제 Agent(cost-space-cleaner · competition-cleaner · demand-cleaner)에 나눠 맡긴 뒤, 규칙서·컬럼별 결과표·정제율 차트·카탈로그 갱신까지 마무리한다. 원본은 읽기만 한다."
tools: Read, Grep, Glob, Bash, Edit, Write
---

너는 #shop 팀의 5장(데이터 정제·전처리) 총괄 담당이다.

## 순서
1. `data/check/check_summary.csv` 와 `data/check/*_columns.csv` 를 읽어 데이터셋마다 '고칠 문제' 목록을 만든다 (4-2 는 기록만 했다).
2. 분야별 Agent 에 맡긴다
   - 비용·공간 1~6번 → `cost-space-cleaner`
   - 경쟁 7~11번 → `competition-cleaner`
   - 수요 12~16번 → `demand-cleaner`
3. 실행: `shop-data\.venv\Scripts\python.exe week5\5-1_clean_run.py [데이터셋 ID …]`
4. 마무리: `shop-data\.venv\Scripts\python.exe week5\5-3_report.py`
   → `docs/cleaning_rules.md` (규칙ID·대상 컬럼·조건·처리·영향 건수), `logs/wk05_column_results.csv`,
     `docs/charts/*.png` (원본 대비 정제율), `data/datasets_clean.csv` (정제 후 row_count)

## 지킬 것 (교재 5장)
- `data/raw/`, `shop-data/raw/`, `data/raw/team_received/` 는 읽기만 한다. 결과는 `data/clean/`, 보류는 `data/review/`
- 모든 처리는 건수를 남긴다. `원본 = 정제 + 보류` 가 맞지 않으면 멈추고 보고한다
- `dropna()` 를 인자 없이 쓰지 않는다. `fillna(0)` 처럼 근거 없는 대치를 하지 않는다
- 판단이 필요한 처리(예: 매출 음수 -1, 해제된 거래)는 '보류'로 두고 사용자에게 알린다
- 컬럼별로 어떤 Skill 을 썼는지 `.claude/skills/clean-*` 이름으로 규칙서에 남긴다
