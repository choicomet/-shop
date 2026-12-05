"""제출용 정제 데이터 압축 파일을 만든다.

실행: 저장소 맨 위 폴더(#shop)에서
    python GPT_제출_1205/정제파일_압축.py
결과: 제출/shop_정제데이터.zip  (원본 data/clean/gpt/ 는 바꾸지 않음)
"""

import csv
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "data/clean/gpt"
OUT = ROOT / "제출/shop_정제데이터.zip"

OWNER = [  # 파일 이름 앞부분 → 담당 (팀 규칙: 1~6 최해성, 7~11·17·18 백승환, 12~16 조준영)
    (("1번", "2번", "3번", "4번", "6번", "6부속", "중대형", "집합", "옛동"), "최해성"),
    (("7번", "8번", "9번", "10번", "11번", "17번", "18번"), "백승환"),
    (("12번", "13번", "14번", "15번", "16번"), "조준영"),
]


def owner(name):
    head = name.split("_")[0]  # "10번", "6부속", "중대형" 처럼 파일 이름 첫 부분을 통째로 비교
    for heads, who in OWNER:
        if head in heads:
            return who
    return "확인 필요"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return sum(1 for _ in csv.reader(f)) - 1


def main():
    files = sorted(p for p in SRC.iterdir() if p.suffix in {".csv", ".jsonld"} or p.name == "검증결과.md")
    if not files:
        raise SystemExit(f"{SRC} 에 파일이 없어요. 브랜치 claude/gpt-cleaning-rules-1204 를 받았는지 확인하세요.")
    lines = ["파일,형식,담당,행 수(CSV만),바이트"]
    for p in files:
        n = rows(p) if p.suffix == ".csv" else ""
        lines.append(f"{p.name},{p.suffix[1:]},{owner(p.name) if p.suffix != '.md' else '공통'},{n},{p.stat().st_size}")
    OUT.parent.mkdir(exist_ok=True)
    with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in files:
            z.write(p, f"shop_정제데이터/{p.name}")
        z.writestr("shop_정제데이터/파일목록.csv", "﻿" + "\n".join(lines) + "\n")
    print(f"파일 {len(files)}개 → {OUT} ({OUT.stat().st_size / 1e6:.1f}MB)")


if __name__ == "__main__":
    main()
