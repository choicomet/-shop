# 2단계 (서울판): input_seoul/{구}/ → 구마다 지식그래프 → web/seoul/ (지도 화면용)
#   python src/build_seoul.py            # 25개 구 모두 (그래프 만들기 + 요약)
#   python src/build_seoul.py 11440 11680  # 고른 구만 다시 만들고 요약은 전체로
#   python src/build_seoul.py --skip-build # 그래프는 그대로 두고 요약만 다시
#
# 구마다 하는 일은 마포구판과 똑같다 (build_mapo_graph.py --sgg 구코드). 이 파일은 그 결과를 모아서
#   web/seoul/{구코드}.json   구 지식그래프 (graph.json 그대로, 그래프 화면과 경쟁 업소 점에 씀)
#   web/seoul/geometry.json   25개 구 상권 경계 합본 (각 구 kg_geometry.json, SPARQL로 뽑은 WKT)
#   web/seoul/dongs.json      서울 전체 행정동 요약: 각 구 graph.json 에서 지도 화면(shop.html)과 같은 길로
#                             행정동 → 관측값·점포·상권을 따라가 필요한 노드만 옮겨 둔 것. 값을 새로 계산하거나 채우지 않는다.
# 서울 전체 그래프(1억 2천만 바이트)를 브라우저가 한 번에 읽을 수 없어서, 화면은 이 요약으로 순위를 매기고
# 후보 동을 고르면 그 구의 graph.json 만 읽는다.
import sys, json, re, shutil, pathlib, subprocess, argparse
from concurrent.futures import ThreadPoolExecutor

HERE = pathlib.Path(__file__).resolve().parents[1]
INP, BUILD, OUT = HERE / "input_seoul", HERE / "seoul_build", HERE / "web" / "seoul"

FOCUS = {  # shop.html 의 FOCUS 와 같은 규칙
    "카페": (re.compile(r"SEMAS-I21201$"), "kgr:cat/SEOULSVC-CS100010"),
    "한식": (re.compile(r"SEMAS-I201\d+$"), "kgr:cat/SEOULSVC-CS100001"),
}
KEEP = {"subtype", "source", "category", "schema:value", "schema:floorLevel", "schema:variableMeasured", "schema:observationDate",
        "schema:numberOfEmployees", "rdfs:comment"}
KEEP_T = {"totalPopulation", "businessCount", "footTraffic", "age20FootTraffic", "age30FootTraffic", "salesAmount", "storeCount",
          "openingRate", "closureRate"}


def mini(n):
    """화면에 필요한 속성만 남긴 노드 (id·이름·좌표·출처는 그대로)"""
    if n is None:
        return None
    m = {k: n[k] for k in ("id", "label", "lat", "lng") if k in n}
    m["props"] = {k: v for k, v in n.get("props", {}).items() if k in KEEP or k.split(":", 1)[-1] in KEEP_T}
    return m


def build_one(sgg):
    out = BUILD / sgg
    r = subprocess.run([sys.executable, str(HERE / "src" / "build_mapo_graph.py"), "--sgg", sgg, "--inp", str(INP / sgg), "--out", str(out)],
                       capture_output=True, text=True, encoding="utf-8")
    out.mkdir(parents=True, exist_ok=True)
    (out / "build.log").write_text(r.stdout + r.stderr, encoding="utf-8")
    return sgg, r.returncode


def summarize(sgg, g, areas, stations):
    byId = {n["id"]: n for n in g["nodes"]}
    ins, outs = {}, {}
    for e in g["edges"]:
        if e["source"] in byId and e["target"] in byId:
            ins.setdefault((e["target"], e["label"]), []).append(e)
            outs.setdefault((e["source"], e["label"]), []).append(e)
    sub = lambda n: n.get("props", {}).get("subtype")
    into = lambda i, lab: [byId[e["source"]] for e in ins.get((i, lab), [])]
    cat = lambda i: next((e["target"] for e in outs.get((i, "hasCategory"), [])), None)
    gu = next(n["label"] for n in g["nodes"] if sub(n) == "Sigungu")

    for ta in (n for n in g["nodes"] if sub(n) == "TradeArea"):
        if ta["id"] in areas:
            continue
        obs = into(ta["id"], "observedAt")
        one = lambda s: mini(next((o for o in obs if sub(o) == s), None))
        floor = {o["props"]["schema:floorLevel"]: mini(o) for o in obs
                 if sub(o) == "FloorRentObservation" and o["props"].get("schema:variableMeasured") == "층별 임대료"}
        share = {}
        txt = str(ta["props"].get("rdfs:comment", "")).split(": ", 1)[-1]
        for part in filter(None, txt.split(", ")):
            name, pct = part.rsplit(" ", 1)
            share[name] = float(pct.rstrip("%"))
        sts = []
        for e in ins.get((ta["id"], "nearby"), []):
            st = byId[e["source"]]
            stations.setdefault(st["id"], mini(st))
            sts.append({"st": st["id"], "dist": round((1 - e["weight"]) * 1000)})
        areas[ta["id"]] = {"node": mini(ta), "rent": one("RentObservation"), "vacancy": one("VacancyObservation"),
                           "conv": one("ConversionRateObservation"), "floor": floor, "share": share, "stations": sts}

    dongs = []
    for d in (n for n in g["nodes"] if sub(n) == "AdminDong"):
        obs = into(d["id"], "observedAt")
        by = lambda s: [o for o in obs if sub(o) == s]
        located = into(d["id"], "locatedIn")
        stores = [s for s in located if sub(s) == "Store"]
        tas = [t["id"] for t in located if sub(t) == "TradeArea"]
        name = d["label"]
        best = max(tas, key=lambda t: areas[t]["share"].get(name, 0)) if tas else None
        types = {}
        for t, (semas, svc) in FOCUS.items():
            comp = sum(1 for s in stores if (c := cat(s["id"])) and semas.search(c))
            types[t] = {"comp": comp, "sales": mini(next((o for o in by("SalesObservation") if cat(o["id"]) == svc), None)),
                        "svc": mini(next((o for o in by("StoreCountObservation") if cat(o["id"]) == svc), None))}
        n = len(stores) or 1
        dongs.append({"id": d["id"], "name": name, "sgg": sgg, "gu": gu,
                      "lat": round(sum(s["lat"] for s in stores) / n, 6), "lng": round(sum(s["lng"] for s in stores) / n, 6),
                      "node": mini(d), "pop": mini((by("PopulationObservation") or [None])[0]),
                      "biz": mini((by("BusinessCountObservation") or [None])[0]), "flow": mini((by("FootTrafficObservation") or [None])[0]),
                      "types": types, "areas": tas, "area": best})
    return gu, dongs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sgg", nargs="*")
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args()
    all_gu = sorted(p.name for p in INP.iterdir() if p.is_dir())
    todo = a.sgg or all_gu
    if not a.skip_build:
        print(f"구 지식그래프 만들기 {len(todo)}곳 (동시에 {a.jobs}개)")
        with ThreadPoolExecutor(a.jobs) as ex:
            for sgg, rc in ex.map(build_one, todo):
                print(f"  {sgg} {'완료' if rc == 0 else '실패 → seoul_build/' + sgg + '/build.log'}")
                if rc:
                    sys.exit(1)

    OUT.mkdir(parents=True, exist_ok=True)
    areas, stations, dongs, gus, shapes, report = {}, {}, [], [], {}, {}
    for sgg in all_gu:
        web = BUILD / sgg / "web"
        g = json.loads((web / "graph.json").read_text(encoding="utf-8"))
        shutil.copyfile(web / "graph.json", OUT / f"{sgg}.json")
        shapes.update(json.loads((web / "kg_geometry.json").read_text(encoding="utf-8")).get("shapes", {}))
        gu, ds = summarize(sgg, g, areas, stations)
        dongs += ds
        gus.append({"sgg": sgg, "name": gu, "dongs": len(ds), "triples": g["meta"].get("triples", 0),
                    "nodes": len(g["nodes"]), "edges": len(g["edges"])})
        r = json.loads((BUILD / sgg / "kg" / "build_stats.json").read_text(encoding="utf-8")).get("report", {})
        r = {k: v for k, v in r.items() if k in ("13번 SGIS 이름 연결 실패", "끊긴 연결(대상 노드 없음)") and v}
        if r:
            report[f"{sgg} {gu}"] = r
        print(f"  {sgg} {gu}: 행정동 {len(ds)} · 트리플 {gus[-1]['triples']:,}")
    meta = dict(g["meta"], scope="서울특별시 25개 구", triples=sum(x["triples"] for x in gus),
                nodes=sum(x["nodes"] for x in gus), edges=sum(x["edges"] for x in gus))
    (OUT / "dongs.json").write_text(json.dumps({"meta": meta, "gus": gus, "dongs": dongs, "areas": areas, "stations": stations},
                                               ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "geometry.json").write_text(json.dumps({"shapes": dict(sorted(shapes.items()))}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "build_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"서울 요약: 구 {len(gus)} · 행정동 {len(dongs)} · 상권 {len(areas)} · 역 {len(stations)} · 트리플 합계 {meta['triples']:,}")


if __name__ == "__main__":
    main()
