"""매핑 파일 검사 (Claude 작성, 2026-12-05).
GPT/Codex가 만든 제출/shop_매핑파일.csv 를 정제 CSV 머리줄·JSON-LD와 맞춰 본다. 파일은 고치지 않는다.
실행: 저장소 맨 위 폴더에서  python GPT_제출_1205/매핑파일_검사.py
"""
import csv, json, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CLEAN = ROOT / "data" / "clean" / "gpt"
MAP = ROOT / "제출" / "shop_매핑파일.csv"
COLS = ["데이터셋", "담당", "정제파일", "컬럼명", "컬럼 뜻", "노드", "어휘", "어휘 IRI", "LOV 어휘집", "값 형식", "비고"]
PREFIX = {
    "schema": "http://schema.org/", "dcterms": "http://purl.org/dc/terms/",
    "rdfs": "http://www.w3.org/2000/01/rdf-schema#", "skos": "http://www.w3.org/2004/02/skos/core#",
    "koad": "http://vocab.datahub.kr/def/administrative-division/", "kosh": "http://localhost:3333/kosh/",
}
OWNER = [({"1번", "2번", "3번", "4번", "6번", "6부속", "중대형", "집합", "옛동"}, "최해성"),
         ({"7번", "8번", "9번", "10번", "11번", "17번", "18번"}, "백승환"),
         ({"12번", "13번", "14번", "15번", "16번"}, "조준영")]
NOT_KG = "(KG 안 씀)"


def owner(name):
    head = name.split("_")[0]
    return next((who for heads, who in OWNER if head in heads), "확인 필요")


def keys_in(obj, out):
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k != "@context":
                out.add(k)
                keys_in(v, out)
    elif isinstance(obj, list):
        for v in obj:
            keys_in(v, out)
    return out


errors = []
need = {}
for f in sorted(CLEAN.glob("*.csv")):
    with f.open(encoding="utf-8-sig", newline="") as h:
        for c in next(csv.reader(h)):
            need[(f.name, c)] = 0
props = {}
for f in sorted(CLEAN.glob("*.csv")):
    ks = set()
    for j in CLEAN.glob(f.stem + "*.jsonld"):  # 7번은 시도별 16개 파일
        keys_in(json.loads(j.read_text(encoding="utf-8")), ks)
    props[f.name] = ks

if not MAP.exists():
    sys.exit(f"매핑 파일이 없음: {MAP}")
with MAP.open(encoding="utf-8-sig", newline="") as h:
    rd = csv.DictReader(h)
    if rd.fieldnames != COLS:
        errors.append(f"머리줄이 다름: {rd.fieldnames} (기대 {COLS})")
    rows = list(rd)

for i, r in enumerate(rows, start=2):
    key = (r.get("정제파일", ""), r.get("컬럼명", ""))
    where = f"{i}행 {key[0]} · {key[1]}"
    if key not in need:
        errors.append(f"{where}: 정제 CSV에 없는 파일·컬럼")
        continue
    need[key] += 1
    if r["담당"] != owner(key[0]):
        errors.append(f"{where}: 담당 {r['담당']!r} → {owner(key[0])!r} 이어야 함")
    if not r["컬럼 뜻"].strip():
        errors.append(f"{where}: 컬럼 뜻 빈칸")
    vocab = [v.strip() for v in r["어휘"].split(";") if v.strip()]
    iris = [v.strip() for v in r["어휘 IRI"].split(";") if v.strip()]
    if vocab == [NOT_KG]:
        if not r["비고"].strip():
            errors.append(f"{where}: KG에 안 쓰는 이유(비고) 빈칸")
        continue
    if not vocab:
        errors.append(f"{where}: 어휘 빈칸 (KG에 안 쓰면 {NOT_KG})")
        continue
    if len(iris) != len(vocab):
        errors.append(f"{where}: 어휘 {len(vocab)}개 / 어휘 IRI {len(iris)}개 수가 다름")
    for n, v in enumerate(vocab):
        if v == "@id":
            want = "@id"
        else:
            p, _, local = v.partition(":")
            if p not in PREFIX or not local:
                errors.append(f"{where}: 모르는 접두사 {v!r}")
                continue
            want = PREFIX[p] + local
        if n < len(iris) and iris[n] != want:
            errors.append(f"{where}: {v} 의 IRI는 {want} 이어야 함 (적힌 값 {iris[n]})")
        if v not in props[key[0]] and want not in props[key[0]]:  # 12번·16번 역_동은 전체 IRI를 키로 씀
            errors.append(f"{where}: {v} 가 이 파일의 JSON-LD에 안 나옴")

for key, n in need.items():
    if n == 0:
        errors.append(f"빠진 컬럼: {key[0]} · {key[1]}")
    elif n > 1:
        errors.append(f"두 번 이상 적힌 컬럼: {key[0]} · {key[1]} ({n}번)")

print(f"정제 CSV 컬럼 {len(need)}개 · 매핑 행 {len(rows)}개 · KG 안 씀 {sum(r.get('어휘', '').strip() == NOT_KG for r in rows)}개")
if errors:
    print(f"문제 {len(errors)}개")
    for e in errors[:200]:
        print(" -", e)
    sys.exit(1)
print("통과: 모든 컬럼이 한 번씩, 어휘는 JSON-LD에 실제로 쓰인 것과 같음")
