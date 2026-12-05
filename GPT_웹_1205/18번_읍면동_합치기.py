"""18번 행정동–법정동 연결을 읍면동 단위로 합친다 (Claude, 2026-12-05).

왜: 7번 원본의 법정동코드는 시골에서 '리'(끝 두 자리가 00이 아님)까지 내려가지만 법정동명은 읍·면 이름뿐이라,
같은 이름(예: 위도면)의 법정동 노드가 리마다 여러 개 생겼다(품질 점검 Q6). 네이버부동산도 읍면동 이름으로 보여 주므로
법정동코드 앞 8자리 + "00"(읍면동 코드)으로 합치고 점포 수는 더한다. 이름은 그 읍면동에서 비어 있지 않은 이름.
입력·출력: data/clean/gpt/18번_행정동_법정동.csv / .jsonld (여러 번 돌려도 결과 같음)
"""
import csv, json, collections, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]
stem = ROOT / "data/clean/gpt/18번_행정동_법정동"
rows = list(csv.DictReader(open(f"{stem}.csv", encoding="utf-8-sig")))
cnt, name = collections.Counter(), {}
for r in rows:
    emd = r["법정동코드"][:8] + "00"
    cnt[(r["동코드8"], emd)] += int(r["점포수"])
    if r["법정동명"]:
        name.setdefault(emd, collections.Counter())[r["법정동명"]] += int(r["점포수"])
old = json.load(open(f"{stem}.jsonld", encoding="utf-8"))
sgg = {}
for n in old["@graph"]:
    if n["@id"].startswith("bdong/") and "schema:containedInPlace" in n:
        sgg.setdefault(n["@id"][6:14] + "00", collections.Counter())[n["schema:containedInPlace"]["@id"]] += 1
out = []
for (d, b), c in sorted(cnt.items()):
    out.append({"동코드8": d, "법정동코드": b, "법정동명": name[b].most_common(1)[0][0] if b in name else "", "점포수": c,
                "동주소": f"dong/{d}", "법정동주소": f"bdong/{b}", "연결주소": f"link/legal/{d}_{b}"})
with open(f"{stem}.csv", "w", encoding="utf-8-sig", newline="") as f:
    w = csv.DictWriter(f, fieldnames=list(out[0])); w.writeheader(); w.writerows(out)
graph = []
for b in sorted({r["법정동코드"] for r in out}):
    n = {"@id": f"bdong/{b}", "@type": "schema:AdministrativeArea", "koad:divisionCode": b}
    if b in name: n["rdfs:label"] = name[b].most_common(1)[0][0]
    if b in sgg: n["schema:containedInPlace"] = {"@id": sgg[b].most_common(1)[0][0]}
    graph.append(n)
for r in out:
    graph.append({"@id": r["연결주소"], "@type": "kosh:LegalDongLink", "kosh:linkAdminDong": {"@id": r["동주소"]},
                  "kosh:linkLegalDong": {"@id": r["법정동주소"]}, "kosh:storeCountInLegalDong": {"@value": str(r["점포수"]), "@type": "xsd:integer"}})
old["@graph"] = graph
json.dump(old, open(f"{stem}.jsonld", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("행", len(rows), "→", len(out), "/ 법정동", len({r["법정동코드"] for r in out}), "/ 이름 없음", sum(1 for n in graph if n["@id"].startswith("bdong/") and "rdfs:label" not in n))
