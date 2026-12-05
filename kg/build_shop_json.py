"""전국 KG를 상권 분석 화면의 읽기 전용 요약으로 내보낸다."""

from collections import Counter, defaultdict
from decimal import Decimal
from fractions import Fraction
from pathlib import Path
from tempfile import NamedTemporaryFile

import pyoxigraph as ox
import simplejson as json

from load_kg import KG, DB

WEB = KG.parent / "web"
BASE = "http://localhost:3333/"
SERVICES = {"커피-음료": "카페", "한식음식점": "한식"}


def pct(numerator, denominator):
    return Decimal(numerator) * 100 / denominator if denominator else None


def evidence(iri, dataset, **values):
    return {"iri": iri, "dataset": dataset, **values}


def build():
    store = ox.Store.read_only(str(DB))
    prefixes = (KG / "prefixes.sparql").read_text(encoding="utf-8")

    def rows(query):
        for result in store.query(prefixes + "\n" + query):
            yield tuple(term.value if term is not None else None for term in result)

    graph = json.loads((WEB / "graph.json").read_bytes(), use_decimal=True)
    m = graph["meta"]
    if len(store) != m["kgTriples"]:
        raise ValueError("KG 적재와 graph.json의 트리플 수가 다릅니다.")
    meta = dict(
        triples=len(store),
        nodes=m["nodeCount"],
        edges=m["edgeCount"],
        periods=m["periods"],
    )
    period = meta["periods"]["임대료·공실률·전환율·서울 점포·매출·유동인구"]
    for dataset in (1, 3, 4, 7, 11, 14, 15):
        observed = rows(f"""SELECT DISTINCT ?period WHERE {{
            ?o prov:wasDerivedFrom dset:{dataset} ; dcterms:issued ?period }}""")
        if max((value for (value,) in observed), default=None) != period:
            raise ValueError(f"{dataset}번 최신 관측 분기와 graph.json 시점이 다릅니다.")
    quarter = str(ox.Literal(period))
    # The graph's display labels and geographic coordinates have already been verified.
    nodes = {n["id"]: n for n in graph["nodes"]}
    parents = {
        c.removeprefix(BASE): p.removeprefix(BASE)
        for c, p in rows("SELECT ?c ?p WHERE { ?c schema:containedInPlace ?p }")
    }
    sidos, sggs, dongs, areas, stations = [], [], {}, {}, {}
    for key, n in nodes.items():
        kind = key.split("/")[0]
        coords = {"lat": n["lat"], "lng": n["lng"]}
        if kind == "sido":
            sidos.append(dict(id=key, name=n["label"]))
        elif kind == "sgg":
            sggs.append(dict(id=key, name=n["label"], sido=parents[key]))
        elif kind == "area":
            areas[key] = dict(
                label=n["label"],
                **coords,
                rent=None,
                vacancy=None,
                conv=None,
                stations=[],
                links=[],
            )
        elif kind == "station":
            stations[key] = dict(name=n["label"], dong=parents[key], **coords)
        elif kind == "dong":
            dongs[key] = dict(
                id=key,
                name=n["label"],
                sgg=parents[key],
                sido=parents[parents[key]],
                **coords,
                pop=None,
                workers=None,
                stores=None,
                flow=None,
                area=None,
                areas=[],
                legal=[],
                types={
                    t: dict(comp=None, sales=None, svc=None, compRefs=[])
                    for t in SERVICES.values()
                },
            )
    totals = Counter(d["sgg"] for d in dongs.values())
    for gu in sggs:
        gu["dongs"] = totals[gu["id"]]

    for pred, field, ds in [
        ("koad:population", "pop", 12),
        ("kosh:workerCount", "workers", 13),
    ]:
        for iri, val in rows(
            f"SELECT ?d ?v WHERE {{ ?d {pred} ?v ; prov:wasDerivedFrom dset:{ds} }}"
        ):
            d = dongs.get(iri.removeprefix(BASE))
            if d is not None:
                d[field] = evidence(iri, ds, value=int(val))

    for iri, d, val in rows(
        f"""SELECT ?o ?d ?v WHERE {{
        ?o prov:wasDerivedFrom dset:15 ; schema:observationAbout ?d ; dcterms:issued {quarter} ; kosh:footTraffic ?v }}"""
    ):
        if d.removeprefix(BASE) in dongs:
            dongs[d.removeprefix(BASE)]["flow"] = evidence(iri, 15, value=int(val))

    sido_avg = {}
    for ds, field, metric in [
        (1, "rent", "임대료"),
        (3, "vacancy", "공실률"),
        (4, "conv", "전환율"),
    ]:
        for iri, a, val in rows(f"""SELECT ?o ?a ?v WHERE {{
            ?o prov:wasDerivedFrom dset:{ds} ; schema:observationAbout ?a ; schema:variableMeasured "{metric}" ;
               schema:additionalType <{BASE}shoptype/소규모> ; dcterms:issued {quarter} ; schema:value ?v .
            FILTER NOT EXISTS {{ ?o schema:floorLevel ?f }} }}"""):
            if a.removeprefix(BASE) in areas:
                areas[a.removeprefix(BASE)][field] = evidence(
                    iri, ds, value=Decimal(val)
                )
            elif a.startswith(BASE + "sido/"):
                values = sido_avg.setdefault(a.removeprefix(BASE), {})
                if field in values:
                    raise ValueError(f"같은 시도·지표·분기의 관측이 여럿입니다: {a} {field}")
                values[field] = evidence(iri, ds, value=Decimal(val))

    for link, dong, code, label, count in rows("""
        SELECT ?link ?dong ?code ?label ?count WHERE {
          ?link a kosh:LegalDongLink ; kosh:linkAdminDong ?dong ;
                kosh:linkLegalDong ?legal ; kosh:storeCountInLegalDong ?count .
          ?legal koad:divisionCode ?code . OPTIONAL { ?legal rdfs:label ?label }
        }"""):
        dongs[dong.removeprefix(BASE)]["legal"].append(
            dict(iri=link, name=label, code=code, stores=int(count))
        )
    for d in dongs.values():
        d["legal"].sort(key=lambda link: (-link["stores"], link["code"]))

    for ds, field in [(11, "svc"), (14, "sales")]:
        names = {label for (label,) in rows(f"""SELECT DISTINCT ?label WHERE {{
            ?o prov:wasDerivedFrom dset:{ds} ; schema:additionalType/skos:prefLabel ?label .
            FILTER(CONTAINS(?label, "커피") || CONTAINS(?label, "한식")) }}""")}
        if not SERVICES.keys() <= names:
            raise ValueError(f"{ds}번 업종명 확인 필요: {sorted(names)}")
        fields = (
            "kosh:storeCount ?v ; kosh:openedStoreCount ?op ; kosh:closedStoreCount ?cl"
            if ds == 11
            else "kosh:salesAmount ?v"
        )
        extra = "?op ?cl" if ds == 11 else ""
        for iri, d, label, val, *rest in rows(
            f"""SELECT ?o ?d ?label ?v {extra} WHERE {{
            VALUES ?label {{ "커피-음료" "한식음식점" }}
            ?o prov:wasDerivedFrom dset:{ds} ; dcterms:issued {quarter} ; schema:observationAbout ?d ;
               schema:additionalType/skos:prefLabel ?label ; {fields} }}"""
        ):
            dong = dongs.get(d.removeprefix(BASE))
            if dong is None:
                continue
            n = int(val)
            if ds == 11:
                op, cl = map(int, rest)
                value = dict(
                    stores=n, opened=op, closed=cl, open=pct(op, n), close=pct(cl, n)
                )
            else:
                value = dict(value=n)
            dong["types"][SERVICES[label]][field] = evidence(iri, ds, **value)

    # Keep ALL the actual store observation IRIs under the size limit using shared
    # prefixes. compRefs index the same suffix list, without duplicating IRIs.
    codes = {
        cat: "카페"
        for (cat,) in rows(
            'SELECT ?c WHERE { ?c prov:wasDerivedFrom dset:8 ; skos:prefLabel "카페" }'
        )
    }
    codes.update(
        {
            cat: "한식"
            for (cat,) in rows(
                f"SELECT ?c WHERE {{ ?c skos:broader <{BASE}induty/I201> }}"
            )
        }
    )
    stores = defaultdict(list)
    for iri, d, cat, val in rows(f"""SELECT ?o ?d ?cat ?v WHERE {{
        ?o prov:wasDerivedFrom dset:7 ; schema:observationAbout ?d ; schema:additionalType ?cat ;
           dcterms:issued {quarter} ; kosh:storeCount ?v }}"""):
        stores[d.removeprefix(BASE)].append((iri, cat, int(val)))
    for key, d in dongs.items():
        values = sorted(stores.get(key, []))
        if values:
            prefix = BASE + "obs/store/" + key.split("/")[1] + "_"
            suffixes = []
            for i, (iri, cat, count) in enumerate(values):
                if not iri.startswith(prefix):
                    raise ValueError(f"7번 관측 IRI 압축 형식 확인 필요: {iri}")
                suffixes.append(iri[len(prefix) :])
                if cat in codes:
                    item = d["types"][codes[cat]]
                    item["comp"] = (item["comp"] or 0) + count
                    item["compRefs"].append(i)
            d["storeEvidence"] = dict(dataset=7, iriPrefix=prefix, suffixes=suffixes)
            d["stores"] = sum(v for _, _, v in values)
        props = nodes[key]["props"]
        if d["stores"] != props.get("점포수") or any(
            d["types"][t]["comp"] != props.get(t + "_점포수") for t in SERVICES.values()
        ):
            raise ValueError(f"graph.json 점포 수 불일치: {key}")

    nearby = defaultdict(set)
    for d, st in rows("SELECT ?d ?s WHERE { ?d kosh:nearStation ?s }"):
        nearby[d.removeprefix(BASE)].add(st.removeprefix(BASE))
    choices = defaultdict(list)
    for iri, d, a, count in rows(
        """SELECT ?link ?d ?a ?n WHERE {
        ?link a kosh:AreaDongLink ; kosh:linkDong ?d ; kosh:linkArea ?a ; kosh:storeCountInArea ?n }"""
    ):
        dk, ak = d.removeprefix(BASE), a.removeprefix(BASE)
        areas[ak]["links"].append(evidence(iri, [6, 7], dong=dk, count=int(count)))
        dongs[dk]["areas"].append(ak)
    for ak, a in areas.items():
        a["links"].sort(key=lambda l: l["dong"])
        a["stations"] = sorted(set().union(*(nearby[l["dong"]] for l in a["links"])))
        denom = sum(l["count"] for l in a["links"])
        for link in a["links"]:
            if denom:
                choices[link["dong"]].append(
                    (Fraction(link["count"], denom), ak, link["iri"])
                )
    for dk, d in dongs.items():
        d["areas"].sort()
        if dk in choices:
            share, ak, iri = min(choices[dk], key=lambda item: (-item[0], item[1]))
            d["area"] = evidence(
                iri, [6, 7], id=ak, share=pct(share.numerator, share.denominator)
            )
    # Nationwide observations reuse the same industry suffixes. Keep each exact
    # suffix once; compRefs still index the dong's original observation order.
    suffix_table = sorted({suffix for d in dongs.values()
                           for suffix in d.get("storeEvidence", {}).get("suffixes", [])})
    suffix_index = {suffix: i for i, suffix in enumerate(suffix_table)}
    for d in dongs.values():
        if ev := d.get("storeEvidence"):
            ev["suffixIds"] = [suffix_index[suffix] for suffix in ev.pop("suffixes")]
    return dict(
        meta=meta,
        sidos=sidos,
        sggs=sggs,
        areas=areas,
        dongs=list(dongs.values()),
        stations=stations,
        sidoAvg=sido_avg,
        storeSuffixes=suffix_table,
    )


def main():
    summary = build()
    size = tuple(len(summary[k]) for k in ("dongs", "sggs", "sidos", "areas"))
    if size != (3558, 256, 16, 368):
        raise ValueError(f"요약 개수 확인 필요: {size}")
    output = WEB / "shop/summary.json"
    output.parent.mkdir(exist_ok=True)
    raw = json.dumps(
        summary, ensure_ascii=False, use_decimal=True, separators=(",", ":")
    ).encode("utf8")
    if len(raw) > 8_000_000:
        raise ValueError(f"파일 크기 초과: {len(raw):,}바이트")
    with NamedTemporaryFile(dir=output.parent, delete=False) as temp:
        temp.write(raw)
    Path(temp.name).replace(output)
    print(f"동·시군구·시도·상권 {size}, {len(raw):,}바이트")


if __name__ == "__main__":
    main()
