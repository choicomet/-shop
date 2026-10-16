# 실습 5-1·5-2 : 정제 Agent 실행 — 팀 데이터셋 16종을 컬럼별 Skill 로 정제한다
# 저장소 루트(C:/github Work/#shop)에서 실행한다.
#   shop-data\.venv\Scripts\python.exe week5\5-1_clean_run.py               # 전부
#   shop-data\.venv\Scripts\python.exe week5\5-1_clean_run.py CS-01 DM-05   # 일부만
#
# 입력  4-1 원본 (data/raw · shop-data/raw · data/raw/team_received) — 읽기만 한다
# 출력  data/clean/<번호>_<이름>.csv       정제 사본 (영문 snake_case 헤더, UTF-8)
#       data/review/<번호>_<이름>_*.csv    보류 행 (지우지 않고 따로 둔다)
#       logs/wk05_<번호>_<ID>.json         컬럼별·규칙별 처리 건수
# 다음  week5\5-3_report.py → 규칙서 · 컬럼별 결과표 · 정제율 차트 · 카탈로그 갱신

import sys
import pathlib
import traceback

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from week5.cleaning.datasets import ALL  # noqa: E402


def main():
    want = sys.argv[1:] or list(ALL)
    failed = []
    for ds_id in want:
        print(f"=== {ds_id}")
        try:
            ALL[ds_id]()
        except Exception:                       # 한 데이터셋이 실패해도 나머지는 계속, 마지막에 알린다
            traceback.print_exc()
            failed.append(ds_id)
    if failed:
        sys.exit(f"실패: {failed}")


if __name__ == "__main__":
    main()
