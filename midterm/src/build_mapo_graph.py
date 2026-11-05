# 2단계: input/ 의 마포구 정제 행 → RDF/XML(데이터셋별) → rdflib 트리플 → kg/instances.ttl → web/graph.json
#   python src/build_mapo_graph.py                     # 마포구 (input/ → rdfxml/, kg/, web/)
#   python src/build_mapo_graph.py --sgg 11680 --inp input_seoul/11680 --out seoul_build/11680   # 다른 구 (서울판, build_seoul.py 가 부름)
#
# 지키는 규칙 (교재 10·11장)
#   - 노드 주소: kgr:{종류}/{출처코드}-{원본 식별자}  (iri() 함수 하나에서만 만든다)
#   - 데이터셋끼리 잇는 선: 허브 관계 kgo:locatedIn · kgo:observedAt · kgo:hasCategory · kgo:nearby
#   - 연결키 5종: kgo:areaCode(K1) · geo:lat/geo:long(K2) · kgo:roadAddress(K3) · kgo:date(K4) · kgo:hasCategory(K5)
#   - 나머지 컬럼 값: 어휘 명세 v2.2 (schema · dc 우선, 없으면 팀 임시 용어)
#   - 팀 임시 용어: kgo: 가 아니라 팀 네임스페이스 team-XX (TEAM_NO 한 곳만 바꾸면 전체가 바뀜)
#   - 빈 값은 트리플을 만들지 않는다. 모든 인스턴스에 prov:wasDerivedFrom.
#   - graph.json: 교재 §5.3 형식 그대로 (meta / nodes / edges, 노드 type은 허브 클래스 7종)
import csv, json, hashlib, pathlib, datetime, re, sys
from collections import Counter, defaultdict
from xml.sax.saxutils import escape, quoteattr

import pandas as pd
from rdflib import Graph, Namespace, URIRef, Literal
from rdflib.namespace import RDF, RDFS, XSD, OWL

# ───────────────────────── 설정 (여기만 바꾼다) ─────────────────────────
TEAM_NO = "XX"                      # 교수님께 팀 번호를 받으면 "03" 처럼 바꾼다
TRACK = "T4"                        # 교재 트랙: T4 지역경제
SCHEMA_NS = "https://schema.org/"   # 어휘 명세 v2.2 표기. http 로 정하면 여기만 바꾼다 (위험점검 12번)
SGG_CODE10 = "1144000000"           # 마포구 (법정동코드 체계의 시군구 행)
FOCUS = {                           # 화면에 올릴 업종 (마포구 점포 3만 2천 개를 다 그리면 화면이 멈춤)
    "카페": dict(semas_s={"I21201"}, semas_m=set(), seoulsvc={"CS100010"}, permit={("휴게음식점", "커피숍"), ("일반음식점", "까페")}),
    "한식": dict(semas_s=set(), semas_m={"I201"}, seoulsvc={"CS100001"}, permit={("일반음식점", "한식")}),
}
REGION_RULE_PENDING = False         # 행정동·법정동 노드를 둘 다 만드는 방식: 사용자 확정 (11/05)
# ────────────────────────────────────────────────────────────────────

HERE = pathlib.Path(__file__).resolve().parents[1]
# 서울 확장 (11/05): 시군구마다 따로 돌릴 수 있게 명령줄 옵션을 받는다. 옵션 없이 돌리면 지금까지처럼 마포구 (input/ → rdfxml/, kg/, web/).
#   python src/build_mapo_graph.py --sgg 11680 --inp input_seoul/11680 --out seoul/11680
import argparse
_ap = argparse.ArgumentParser(description="정제 행 → RDF/XML → 트리플 → graph.json")
_ap.add_argument("--sgg", default=SGG_CODE10[:5], help="시군구 코드 5자리 (기본: 마포구 11440)")
_ap.add_argument("--inp", default=None, help="입력 폴더 (기본: input/)")
_ap.add_argument("--out", default=None, help="출력 폴더 (기본: 이 폴더의 rdfxml/ kg/ web/)")
ARGS = _ap.parse_args() if __name__ == "__main__" else _ap.parse_args([])
SGG_CODE10 = ARGS.sgg + "00000"
INP = pathlib.Path(ARGS.inp) if ARGS.inp else HERE / "input"
OUTROOT = pathlib.Path(ARGS.out) if ARGS.out else HERE
XMLDIR, KGDIR, WEBDIR = OUTROOT / "rdfxml", OUTROOT / "kg", OUTROOT / "web"
STANDALONE = ARGS.out is None          # 더블클릭용 화면 파일은 마포구 기본 실행에서만 만든다
GU = "마포구"                           # 시군구 이름. build_regions 에서 법정동 참고표로 다시 정한다

BASE = "https://example.ac.kr/kg/2026/"
NS = {
    "rdf": str(RDF), "rdfs": str(RDFS), "xsd": str(XSD), "owl": str(OWL),
    "kgo": BASE + "ontology#",
    "kgd": BASE + "dataset/",
    f"t{TEAM_NO}": BASE + f"ontology/team-{TEAM_NO}#",
    "schema": SCHEMA_NS,
    "dc": "http://purl.org/dc/elements/1.1/",
    "geo": "http://www.w3.org/2003/01/geo/wgs84_pos#",
    "gsp": "http://www.opengis.net/ont/geosparql#",
    "prov": "http://www.w3.org/ns/prov#",
    "skos": "http://www.w3.org/2004/02/skos/core#",
}
KGR = BASE + "resource/"
T = f"t{TEAM_NO}"
KGO, TEAM, GEO, SKOS, GSP, SCHEMA = (Namespace(NS[k]) for k in ("kgo", T, "geo", "skos", "gsp", "schema"))
HUB = ["Place", "AdministrativeArea", "Organization", "Event", "Observation", "Category", "Dataset"]

# 팀 임시 용어 정의 (교재 10장: domain · range · label · comment 4가지 + 허브/표준 어휘에 상속)
#   이름: (종류, 한글 이름, 설명, domain, range, 상위 용어)
TERMS = {
    # 클래스
    "LegalDong": ("class", "법정동", "법정동코드 10자리로 식별되는 법정 행정구역.", None, None, "kgo:AdministrativeArea"),
    "AdminDong": ("class", "행정동", "행정안전부 행정동 코드 8자리로 식별되는 행정 구역. 법정동과 일대일로 맞지 않는다.", None, None, "kgo:AdministrativeArea"),
    "Sigungu": ("class", "시군구", "시군구 단위 행정구역.", None, None, "kgo:AdministrativeArea"),
    "TradeArea": ("class", "상권", "한국부동산원이 정한 상권 구획 (상권 구획도 6번, 임대동향 1~4번의 지역 단위).", None, None, "kgo:Place"),
    "Store": ("class", "점포", "소상공인시장진흥공단 상가정보의 점포 한 곳.", None, None, "kgo:Place"),
    "FoodPermit": ("class", "음식점 인허가 영업소", "휴게·일반음식점 인허가 한 건이 가리키는 영업소.", None, None, "kgo:Place"),
    "CommercialTrade": ("class", "상업업무용 부동산 매매", "국토부 상업업무용 부동산 매매 신고 한 건.", None, None, "kgo:Event"),
    "RentObservation": ("class", "임대료 관측", "부동산원 상권 임대료 (천원/㎡) 한 분기 값.", None, None, "kgo:Observation"),
    "FloorRentObservation": ("class", "층별 임대료·효용비율 관측", "부동산원 상권 층별 임대료 또는 효용비율 한 분기 값.", None, None, "kgo:Observation"),
    "VacancyObservation": ("class", "공실률 관측", "부동산원 상권 공실률 한 분기 값.", None, None, "kgo:Observation"),
    "ConversionRateObservation": ("class", "전환율 관측", "부동산원 상권 전환율 한 분기 값.", None, None, "kgo:Observation"),
    "StoreCountObservation": ("class", "점포 수 관측", "서울시 상권분석 행정동×업종 점포 수 한 분기 값.", None, None, "kgo:Observation"),
    "SalesObservation": ("class", "추정매출 관측", "서울시 상권분석 행정동×업종 추정매출 한 분기 값.", None, None, "kgo:Observation"),
    "FootTrafficObservation": ("class", "길단위인구 관측", "서울시 상권분석 행정동 길단위인구 한 분기 값.", None, None, "kgo:Observation"),
    "PopulationObservation": ("class", "주민등록 인구 관측", "행정안전부 행정동 주민등록 인구 한 달 값.", None, None, "kgo:Observation"),
    "BusinessCountObservation": ("class", "사업체·종사자 관측", "SGIS 읍면동 사업체·종사자 수 한 해 값.", None, None, "kgo:Observation"),
    "ProximityLink": ("class", "근접 관측", "두 장소 사이 거리(m)를 기록한 관측. kgo:nearby 선의 거리 근거.", None, None, "kgo:Observation"),
    # 프로퍼티
    "adminDongCode": ("prop", "행정동 코드", "행정안전부 행정동 코드 8자리. kgo:areaCode(법정동 10자리)와 다른 체계.", "kgo:AdministrativeArea", "xsd:string", "dc:identifier"),
    "branchName": ("prop", "지점명", "점포의 지점 이름.", "kgo:Place", "xsd:string", "schema:name"),
    "lotAddress": ("prop", "지번주소", "지번 주소 문자열.", "kgo:Place", "xsd:string", "schema:address"),
    "lotNumber": ("prop", "지번(마스킹)", "가려진 지번. 국토부가 앞자리만 공개.", "kgo:Event", "xsd:string", "schema:address"),
    "landArea": ("prop", "대지면적", "대지면적(㎡).", "kgo:Event", "xsd:decimal", "schema:value"),
    "buildingType": ("prop", "건물유형", "집합/일반.", "kgo:Event", "xsd:string", "schema:additionalType"),
    "buildingUse": ("prop", "건물용도", "제2종근린생활 등 건물 용도.", "kgo:Event", "xsd:string", "schema:additionalType"),
    "landUseZone": ("prop", "용도지역", "일반상업, 제2종일반주거 등.", "kgo:Event", "xsd:string", "schema:additionalType"),
    "dealingType": ("prop", "거래유형", "중개거래/직거래.", "kgo:Event", "xsd:string", "schema:additionalType"),
    "agentDistrictName": ("prop", "중개사무소 시군구", "중개사무소가 있는 시군구 이름.", "kgo:Event", "xsd:string", "schema:name"),
    "shareDealing": ("prop", "지분거래 여부", "지분거래 표시.", "kgo:Event", "xsd:string", "schema:additionalType"),
    "businessStatus": ("prop", "영업상태", "인허가 영업상태 (영업/정상 등).", "kgo:Place", "xsd:string", "schema:additionalType"),
    "permitType": ("prop", "인허가 종류", "휴게음식점 또는 일반음식점.", "kgo:Place", "xsd:string", "schema:additionalType"),
    "storeCount": ("prop", "전체 점포 수", "그 분기 전체 점포 수.", "kgo:Observation", "xsd:integer", "schema:value"),
    "generalStoreCount": ("prop", "일반 점포 수", "프랜차이즈가 아닌 점포 수.", "kgo:Observation", "xsd:integer", "schema:value"),
    "franchiseStoreCount": ("prop", "프랜차이즈 점포 수", "프랜차이즈 점포 수.", "kgo:Observation", "xsd:integer", "schema:value"),
    "openedStoreCount": ("prop", "개업 점포 수", "그 분기 개업 점포 수.", "kgo:Observation", "xsd:integer", "schema:value"),
    "closedStoreCount": ("prop", "폐업 점포 수", "그 분기 폐업 점포 수.", "kgo:Observation", "xsd:integer", "schema:value"),
    "openingRate": ("prop", "개업률(%)", "점포 수 대비 개업 비율.", "kgo:Observation", "xsd:decimal", "schema:value"),
    "closureRate": ("prop", "폐업률(%)", "점포 수 대비 폐업 비율.", "kgo:Observation", "xsd:decimal", "schema:value"),
    "totalPopulation": ("prop", "총인구", "주민등록 총인구.", "kgo:Observation", "xsd:integer", "schema:value"),
    "malePopulation": ("prop", "남자 인구", "주민등록 남자 인구.", "kgo:Observation", "xsd:integer", "schema:value"),
    "femalePopulation": ("prop", "여자 인구", "주민등록 여자 인구.", "kgo:Observation", "xsd:integer", "schema:value"),
    "businessCount": ("prop", "사업체 수", "SGIS 사업체 수.", "kgo:Observation", "xsd:integer", "schema:value"),
    "distanceMeters": ("prop", "거리(m)", "두 장소 사이 거리(미터).", "kgo:Observation", "xsd:decimal", "schema:value"),
    "linkFrom": ("prop", "근접 시작 장소", "근접 관측의 한쪽 장소.", "kgo:Observation", "kgo:Place", "kgo:observedAt"),
    "linkTo": ("prop", "근접 끝 장소", "근접 관측의 다른 쪽 장소.", "kgo:Observation", "kgo:Place", "kgo:observedAt"),
}
# 14·15번 측정 항목 (컬럼 이름 규칙으로 만든다. v2.2 명세의 임의제작 이름과 같음)
_PART = {"thsmon": "", "mdwk": "weekday", "wkend": "weekend", "mon": "mon", "tues": "tue", "wed": "wed", "thur": "thu",
         "fri": "fri", "sat": "sat", "sun": "sun", "ml": "male", "fml": "female", "tot": ""}
_PART_KO = {"thsmon": "분기", "mdwk": "주중", "wkend": "주말", "mon": "월요일", "tues": "화요일", "wed": "수요일", "thur": "목요일",
            "fri": "금요일", "sat": "토요일", "sun": "일요일", "ml": "남성", "fml": "여성", "tot": "전체"}


def measure_name(col):
    """thsmon_selng_amt → salesAmount, tmzon_11_14_selng_co → time11to14SalesCount, agrde_60_above_flpop_co → age60PlusFootTraffic"""
    c = col.lower()
    kind = "SalesAmount" if c.endswith("_selng_amt") else "SalesCount" if c.endswith("_selng_co") else "FootTraffic"
    head = re.sub(r"_(selng_amt|selng_co|flpop_co)$", "", c)
    ko_kind = {"SalesAmount": "매출액", "SalesCount": "매출 건수", "FootTraffic": "길단위인구"}[kind]
    m = re.match(r"tmzon_(\d\d)_(\d\d)$", head)
    if m:
        pre, ko = f"time{m[1]}to{m[2]}", f"{m[1]}~{m[2]}시"
    elif (m := re.match(r"agrde_(\d\d)(_above)?$", head)):
        pre, ko = f"age{m[1]}{'Plus' if m[2] else ''}", f"{m[1]}대{' 이상' if m[2] else ''}"
    else:
        pre, ko = _PART[head], _PART_KO[head]
    name = (pre + kind) if pre else (kind[0].lower() + kind[1:])
    return name, f"{ko} {ko_kind}".strip()


# ───────────────────────── 공통 함수 ─────────────────────────
def iri(kind, source, ident):
    """kgr:{종류}/{출처코드}-{원본 식별자} — 노드 주소는 여기서만 만든다 (교재 11장 ①)"""
    return f"{KGR}{kind}/{source}-{str(ident).strip()}"


def missing(v):
    return v is None or (isinstance(v, float) and v != v) or str(v).strip() in ("", "nan", "None", "<NA>")


def short_hash(*parts, n=8):
    return hashlib.md5("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()[:n]


def read(name):
    # 서울판 입력은 파일 이름에 "_mapo" 가 없다 (예: 12_population.csv). 둘 다 찾는다.
    for n in (name, name.replace("_mapo", "")):
        p = INP / n
        if p.exists():
            return pd.read_csv(p, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    return None


class Doc:
    """데이터셋 하나의 RDF/XML 문서. 자원(주어)마다 타입과 (술어, 값) 목록을 모은다."""

    def __init__(self, fname, title, owner, note=""):
        self.fname, self.title, self.owner, self.note = fname, title, owner, note
        self.res = {}           # iri → {"types": [...], "props": [...]}
        self.order = []

    def node(self, s, *types):
        if s not in self.res:
            self.res[s] = {"types": [], "props": []}
            self.order.append(s)
        for t in types:
            if t not in self.res[s]["types"]:
                self.res[s]["types"].append(t)
        return s

    def lit(self, s, pred, v, dtype=None, lang=None):
        if missing(v):
            return                       # 빈 값 → 트리플 없음 (교재 11장 ③)
        self.res[s]["props"].append((pred, str(v).strip(), dtype, lang, None))

    def ref(self, s, pred, o):
        if missing(o):
            return
        self.res[s]["props"].append((pred, None, None, None, o))

    def label(self, s, text):
        self.lit(s, "rdfs:label", text, lang="ko")

    def write(self):
        XMLDIR.mkdir(parents=True, exist_ok=True)
        out = ['<?xml version="1.0" encoding="UTF-8"?>',
               f"<!-- {escape(self.title)} · 담당: {escape(self.owner)} -->",
               f"<!-- {GU} 실제 정제 행 · 중간발표 그래프 프로토타입 · build_mapo_graph.py 가 생성 -->"]
        if self.note:
            out.append(f"<!-- {escape(self.note)} -->")
        out.append("<rdf:RDF")
        for p, u in NS.items():
            if p in ("owl",):
                continue
            out.append(f'    xmlns:{p}="{u}"')
        out[-1] += ">"
        for s in self.order:
            r = self.res[s]
            el = qname(r["types"][0]) if r["types"] else "rdf:Description"
            out.append(f"\n  <{el} rdf:about={quoteattr(s)}>")
            for t in r["types"][1:]:
                out.append(f"    <rdf:type rdf:resource={quoteattr(expand(t))}/>")
            for pred, v, dt, lang, o in r["props"]:
                if o is not None:
                    out.append(f"    <{pred} rdf:resource={quoteattr(expand(o))}/>")
                elif lang:
                    out.append(f'    <{pred} xml:lang="{lang}">{escape(v)}</{pred}>')
                elif dt:
                    out.append(f"    <{pred} rdf:datatype={quoteattr(expand(dt))}>{escape(v)}</{pred}>")
                else:
                    out.append(f"    <{pred}>{escape(v)}</{pred}>")
            out.append(f"  </{el}>")
        out.append("\n</rdf:RDF>\n")
        (XMLDIR / self.fname).write_text("\n".join(out), encoding="utf-8")
        return XMLDIR / self.fname


def expand(q):
    if q.startswith("http"):
        return q
    p, l = q.split(":", 1)
    return NS[p] + l


def qname(q):
    return q if not q.startswith("http") else q


USED = Counter()                         # 쓴 팀 용어 (정의 누락 검사용)


def t(name):
    USED[name] += 1
    return f"{T}:{name}"


def num(v):
    """정제본 숫자 문자열 → (값, 타입). 정수면 integer, 아니면 decimal. 값은 바꾸지 않는다."""
    if missing(v):
        return None, None
    s = str(v).strip()
    if re.fullmatch(r"-?\d+", s):
        return s, "xsd:integer"
    if re.fullmatch(r"-?\d+\.0+", s):
        return s.split(".")[0], "xsd:integer"
    return s, "xsd:decimal"


def add_num(doc, s, pred, v, force=None):
    val, dt = num(v)
    if val is not None:
        doc.lit(s, pred, val, force or dt)


def q_compact(q):           # "2026-Q2" → "2026Q2" (IRI 용)
    return q.replace("-", "")


def latest(series):
    return max(x for x in series if x)


def ds(no):
    return f"kgd:{no}"


# ───────────────────────── 0. 행정구역 ─────────────────────────
def build_regions(stores, docs):
    global GU
    ref = read("ref_legal_dong_mapo.csv")
    GU = ref.loc[ref["area_code"] == SGG_CODE10, "full_name"].iloc[0].split()[-1]
    n_legal, n_adm = int((ref["area_code"] != SGG_CODE10).sum()), stores["adm_dong_code"].nunique()
    d = Doc("00_regions.rdf", f"행정구역 노드 ({GU} · 법정동 {n_legal} · 행정동 {n_adm})", "공통",
            "행정동·법정동 두 종류를 모두 만드는 방식 (위험점검 1번 A안, 11/05 확정). 행정동↔법정동 선은 공식 대응표가 아니라 7번 상가정보 조합 기준")
    docs.append(d)
    sgg = iri("area", "LEGALDONG", SGG_CODE10)
    d.node(sgg, "kgo:AdministrativeArea", t("Sigungu"))
    d.label(sgg, GU)
    d.lit(sgg, "schema:name", f"서울특별시 {GU}", lang="ko")
    d.lit(sgg, "kgo:areaCode", SGG_CODE10, "xsd:string")
    d.ref(sgg, "prov:wasDerivedFrom", "kgd:REF-LEGALDONG")
    for code, full in zip(ref["area_code"], ref["full_name"]):
        if code == SGG_CODE10:
            continue
        s = d.node(iri("area", "LEGALDONG", code), "kgo:AdministrativeArea", t("LegalDong"))
        d.label(s, full.split()[-1])
        d.lit(s, "schema:name", full, lang="ko")
        d.lit(s, "kgo:areaCode", code, "xsd:string")
        d.ref(s, "kgo:locatedIn", sgg)
        d.ref(s, "prov:wasDerivedFrom", "kgd:REF-LEGALDONG")
    adm = stores.groupby(["adm_dong_code", "adm_dong_name"]).size().reset_index()
    for code, name in zip(adm["adm_dong_code"], adm["adm_dong_name"]):
        s = d.node(iri("area", "ADMINDONG", code), "kgo:AdministrativeArea", t("AdminDong"))
        d.label(s, name)
        d.lit(s, "schema:name", f"서울특별시 {GU} {name}", lang="ko")
        d.lit(s, t("adminDongCode"), code, "xsd:string")
        d.ref(s, "kgo:locatedIn", sgg)
        d.ref(s, "prov:wasDerivedFrom", ds(7))
    # 행정동 ↔ 법정동: 공식 연계표(행안부)를 못 받아서, 7번 상가정보에 두 코드가 같이 적힌 조합으로 대신한다 (임시)
    pairs = stores.groupby(["adm_dong_code", "area_code"]).size().rename("n").reset_index()
    for a, l, n in zip(pairs["adm_dong_code"], pairs["area_code"], pairs["n"]):
        d.ref(iri("area", "ADMINDONG", a), "gsp:sfIntersects", iri("area", "LEGALDONG", l))
    pairs.to_csv(KGDIR / "admindong_legaldong_pairs_from_7.csv", index=False, encoding="utf-8-sig")
    return d


# ───────────────────────── 1~4, 6. 부동산원 상권 ─────────────────────────
RONE = [  # 번호, 파일, 값 컬럼, 측정 이름, 단위, 팀 클래스, 출처코드
    (1, "01_rone_rent_area.csv", "rent_krw1000_per_m2", "임대료", "천원/㎡", "RentObservation", "RENT"),
    (3, "03_rone_vacancy_area.csv", "vacancy_rate_pct", "공실률", "%", "VacancyObservation", "VACANCY"),
    (4, "04_rone_convrate_area.csv", "conversion_rate_pct", "전환율", "%", "ConversionRateObservation", "CONV"),
]
FLOOR_CODE = {"1층": "F1", "2층": "F2", "지하1층": "B1"}


def build_rone(docs):
    ta, share = read("06_trade_area.csv"), read("06_trade_area_dong_share.csv")
    gj = json.loads((INP / "06_trade_area.geojson").read_text(encoding="utf-8"))
    geom = {str(f["properties"]["sec_seq"]): f["geometry"] for f in gj["features"]}
    d6 = Doc("06_tradeAreas.rdf", f"6. 부동산원 상권 구획도 ({GU} 점포가 들어 있는 상권 {len(ta)}곳)", "최해성")
    docs.append(d6)
    by_name = {}
    for r in ta.itertuples():
        s = d6.node(iri("place", "RONE", r.sec_seq), "kgo:Place", t("TradeArea"))
        by_name[r.sec_nm] = (s, r.sec_seq)
        d6.label(s, r.sec_nm)
        d6.lit(s, "schema:name", r.sec_nm, lang="ko")
        d6.lit(s, "dc:identifier", r.sec_seq)
        d6.lit(s, "schema:temporalCoverage", r.year)
        d6.lit(s, "geo:lat", r.centroid_lat, "xsd:decimal")
        d6.lit(s, "geo:long", r.centroid_lng, "xsd:decimal")
        g = geom[r.sec_seq]
        ring = g["coordinates"][0] if g["type"] == "Polygon" else g["coordinates"][0][0]
        gs = d6.node(iri("geom", "RONE", r.sec_seq), "gsp:Geometry")
        d6.lit(gs, "gsp:asWKT", "POLYGON((" + ", ".join(f"{x} {y}" for x, y in ring) + "))", "gsp:wktLiteral")
        d6.ref(s, "gsp:hasGeometry", gs)
        sh = share[share["sec_seq"] == r.sec_seq].sort_values("share_pct", ascending=False)
        d6.lit(s, "rdfs:comment", "상권 경계 안 점포(7번, 서울 전체) 기준 행정동별 비율: " +
               ", ".join(f"{n} {p}%" for n, p in zip(sh["adm_dong_name"], sh["share_pct"])), lang="ko")
        for code, sg in zip(sh["adm_dong_code"], sh["sgg_code"]):
            if sg == SGG_CODE10[:5]:
                d6.ref(s, "kgo:locatedIn", iri("area", "ADMINDONG", code))
        d6.ref(s, "prov:wasDerivedFrom", ds(6))
    owner = "최해성"
    for no, fname, col, item, unit, cls, code in RONE:
        df = read(fname)
        if df.empty:  # 이 구 상권이 부동산원 조사 대상이 아님 (예: 도봉구 쌍문역) → 빈 파일만 남긴다
            docs.append(Doc(f"{no:02d}_{fname[3:-9]}.rdf", f"{no}. 부동산원 {item} ({GU} 상권은 조사 행 없음)", owner))
            continue
        q = latest(df["quarter"])
        df = df[df["quarter"] == q]
        doc = Doc(f"{no:02d}_{fname[3:-9]}.rdf", f"{no}. 부동산원 {item} ({q}, {GU} 상권)", owner)
        docs.append(doc)
        for r in df.itertuples():
            place, sec = by_name[r.area_name]
            s = doc.node(iri("obs", f"RONE-{code}", f"{sec}-{q_compact(q)}"), "kgo:Observation", t(cls))
            doc.label(s, f"{r.area_name} {item} {q}")
            doc.lit(s, "schema:observationDate", q)
            doc.lit(s, "schema:variableMeasured", item, lang="ko")
            add_num(doc, s, "schema:value", getattr(r, col), "xsd:decimal")
            doc.lit(s, "schema:unitText", unit)
            doc.lit(s, "schema:isPartOf", r.source_statbl_id)
            doc.ref(s, "kgo:observedAt", place)
            doc.ref(s, "prov:wasDerivedFrom", ds(no))
    df = read("02_rone_floor_area.csv")
    if df.empty:
        docs.append(Doc("02_floorRent.rdf", f"2. 부동산원 층별 임대료·효용비율 ({GU} 상권은 조사 행 없음)", owner))
        return by_name
    q = latest(df["quarter"])
    df = df[df["quarter"] == q]
    doc = Doc("02_floorRent.rdf", f"2. 부동산원 층별 임대료·효용비율 ({q}, {GU} 상권)", owner)
    docs.append(doc)
    for r in df.itertuples():
        place, sec = by_name[r.area_name]
        for col, item, unit, code in [("rent_krw1000_per_m2", "층별 임대료", "천원/㎡", "FLOORRENT"),
                                      ("floor_utility_ratio_pct", "층별 효용비율", "%", "FLOORUTIL")]:
            s = doc.node(iri("obs", f"RONE-{code}", f"{sec}-{FLOOR_CODE.get(r.floor, short_hash(r.floor, n=4))}-{q_compact(q)}"),
                         "kgo:Observation", t("FloorRentObservation"))
            doc.label(s, f"{r.area_name} {r.floor} {item.replace('층별 ', '')} {q}")
            doc.lit(s, "schema:observationDate", q)
            doc.lit(s, "schema:floorLevel", r.floor)
            doc.lit(s, "schema:variableMeasured", item, lang="ko")
            add_num(doc, s, "schema:value", getattr(r, col), "xsd:decimal")
            doc.lit(s, "schema:unitText", unit)
            doc.lit(s, "schema:isPartOf", r.source_statbl_id)
            doc.ref(s, "kgo:observedAt", place)
            doc.ref(s, "prov:wasDerivedFrom", ds(2))
    return by_name


# ───────────────────────── 5. 실거래가 ─────────────────────────
def build_trades(docs):
    df = read("05_molit_trade.csv")
    year = latest(df["deal_date"])[:4]
    df = df[df["deal_date"].str.startswith(year)].sort_values("trade_seq", key=lambda s: s.astype(int))
    doc = Doc("05_trades.rdf", f"5. 국토부 상업업무용 매매 실거래가 ({year}년, {GU}, 해제 거래 제외)", "최해성",
              "원본에 거래 번호가 없어 노드 주소 = 거래 내용 10개 칸의 md5 앞 10자리 (같은 내용이 또 있으면 -2, -3)")
    docs.append(doc)
    seen = Counter()
    for r in df.itertuples():
        key = short_hash(r.sgg_code, r.umd_name, r.masked_jibun, r.deal_date, r.deal_amount_10k_krw, r.building_area_m2,
                         r.land_area_m2, r.floor, r.build_year, r.building_use, n=10)
        seen[key] += 1
        ident = key if seen[key] == 1 else f"{key}-{seen[key]}"
        s = doc.node(iri("event", "MOLIT", ident), "kgo:Event", t("CommercialTrade"))
        amt = r.deal_amount_10k_krw.split(".")[0] if r.deal_amount_10k_krw else ""
        doc.label(s, f"{r.umd_name} {r.building_use} 매매 {int(amt):,}만원 ({r.deal_date})" if amt else f"{r.umd_name} 매매 ({r.deal_date})")
        doc.lit(s, "kgo:date", r.deal_date, "xsd:date")
        add_num(doc, s, "schema:price", r.deal_amount_10k_krw)
        doc.lit(s, "schema:priceCurrency", "KRW")
        doc.lit(s, "schema:unitText", "만원")
        add_num(doc, s, "schema:floorSize", r.building_area_m2, "xsd:decimal")
        add_num(doc, s, t("landArea"), r.land_area_m2, "xsd:decimal")
        add_num(doc, s, "schema:floorLevel", r.floor)
        doc.lit(s, "schema:yearBuilt", r.build_year, "xsd:gYear")
        doc.lit(s, t("buildingType"), r.building_type)
        doc.lit(s, t("buildingUse"), r.building_use)
        doc.lit(s, t("landUseZone"), r.land_use)
        doc.lit(s, "schema:buyer", r.buyer_type)
        doc.lit(s, "schema:agent", r.seller_type)
        doc.lit(s, t("dealingType"), r.dealing_type)
        doc.lit(s, t("agentDistrictName"), r.agent_sgg_name)
        doc.lit(s, t("shareDealing"), r.share_dealing)
        doc.lit(s, t("lotNumber"), r.masked_jibun)
        doc.lit(s, "kgo:areaCode", r.area_code, "xsd:string")
        doc.ref(s, "kgo:locatedIn", iri("area", "LEGALDONG", r.area_code))
        doc.ref(s, "prov:wasDerivedFrom", ds(5))


# ───────────────────────── 7·8. 상가정보 · 업종 코드 ─────────────────────────
def focus_of_store(cat_m, cat_s):
    for k, f in FOCUS.items():
        if cat_s in f["semas_s"] or cat_m in f["semas_m"]:
            return k
    return None


def build_stores(stores, docs):
    st = stores.copy()
    st["focus"] = [focus_of_store(m, s) for m, s in zip(st["cat_m_code"], st["cat_s_code"])]
    st = st[st["focus"].notna()]
    doc = Doc("07_stores.rdf", f"7. 소진공 상가정보 ({GU}, {'·'.join(FOCUS)} {len(st):,}곳)", "백승환")
    docs.append(doc)
    for r in st.itertuples():
        s = doc.node(iri("place", "SEMAS", r.store_id), "kgo:Place", t("Store"))
        doc.label(s, r.name)
        doc.lit(s, "schema:name", r.name, lang="ko")
        doc.lit(s, t("branchName"), r.branch)
        doc.lit(s, "dc:identifier", r.store_id)
        doc.ref(s, "kgo:hasCategory", iri("cat", "SEMAS", r.cat_s_code))
        doc.lit(s, "schema:isicV4", r.ksic_code)
        doc.lit(s, "kgo:areaCode", r.area_code, "xsd:string")
        doc.ref(s, "kgo:locatedIn", iri("area", "LEGALDONG", r.area_code))
        doc.ref(s, "kgo:locatedIn", iri("area", "ADMINDONG", r.adm_dong_code))
        doc.lit(s, "kgo:roadAddress", r.road_addr)
        doc.lit(s, t("lotAddress"), r.jibun_addr)
        doc.lit(s, "schema:floorLevel", r.floor)
        doc.lit(s, "geo:lat", r.lat, "xsd:decimal")
        doc.lit(s, "geo:long", r.lng, "xsd:decimal")
        doc.ref(s, "prov:wasDerivedFrom", ds(7))
    # 8. 업종 코드: 고른 업종의 소분류와 그 위 중·대분류만
    code = read("08_industry_code.csv")
    keep = set(st["cat_s_code"])
    code = code[code["cat_s_code"].isin(keep)]
    d8 = Doc("08_industryCodes.rdf", f"8. 상권업종 코드 ({len(code)}개 소분류 + 상위 분류)", "백승환")
    docs.append(d8)
    done = set()
    for r in code.itertuples():
        for lv, c, n, parent in [("대", r.cat_l_code, r.cat_l_name, None), ("중", r.cat_m_code, r.cat_m_name, r.cat_l_code),
                                 ("소", r.cat_s_code, r.cat_s_name, r.cat_m_code)]:
            if c in done:
                continue
            done.add(c)
            s = d8.node(iri("cat", "SEMAS", c), "kgo:Category")
            d8.label(s, n)
            d8.lit(s, "schema:name", n, lang="ko")
            d8.lit(s, "schema:codeValue", c)
            d8.lit(s, "rdfs:comment", f"소진공 상권업종 {lv}분류", lang="ko")
            if parent:
                d8.ref(s, "skos:broader", iri("cat", "SEMAS", parent))
            d8.ref(s, "prov:wasDerivedFrom", ds(8))
    return st


# ───────────────────────── 9·10. 인허가 ─────────────────────────
def build_permits(docs):
    df = read("10_food_license_open.csv")
    want = {p: k for k, f in FOCUS.items() for p in f["permit"]}
    df = df[[(a, b) in want for a, b in zip(df["license_type"], df["business_type"])]]
    out = {}
    for no, kind in [(9, "휴게음식점"), (10, "일반음식점")]:
        part = df[df["license_type"] == kind]
        doc = Doc(f"{no:02d}_{'restCafe' if no == 9 else 'restaurant'}Permits.rdf",
                  f"{no}. {kind} 인허가 (백승환 GitHub 영업 중 파일, {GU}, {len(part):,}건)", "백승환")
        docs.append(doc)
        for r in part.itertuples():
            s = doc.node(iri("place", "LOCALDATA", r.license_id), "kgo:Place", t("FoodPermit"))
            doc.label(s, r.name)
            doc.lit(s, "schema:name", r.name, lang="ko")
            doc.lit(s, "dc:identifier", r.license_id)
            doc.lit(s, t("permitType"), kind)
            doc.lit(s, t("businessStatus"), r.status)
            doc.lit(s, "schema:foundingDate", r.license_date, "xsd:date")
            doc.lit(s, "schema:additionalType", r.business_type)
            c = iri("cat", "LOCALDATA", short_hash(kind, r.business_type))
            out[c] = (kind, r.business_type, no)
            doc.ref(s, "kgo:hasCategory", c)
            doc.lit(s, "kgo:roadAddress", r.road_addr)
            doc.lit(s, t("lotAddress"), r.jibun_addr)
            doc.lit(s, "dc:publisher", r.opn_atmy_code)
            add_num(doc, s, "schema:floorSize", r.area_m2, "xsd:decimal")
            doc.lit(s, "schema:dateModified", r.last_modified, "xsd:dateTime")
            doc.lit(s, "geo:lat", r.lat, "xsd:decimal")
            doc.lit(s, "geo:long", r.lng, "xsd:decimal")
            if r.area_match_level == "dong":
                doc.lit(s, "kgo:areaCode", r.area_code, "xsd:string")
                doc.ref(s, "kgo:locatedIn", iri("area", "LEGALDONG", r.area_code))
            else:
                doc.ref(s, "kgo:locatedIn", iri("area", "LEGALDONG", SGG_CODE10))
            doc.ref(s, "prov:wasDerivedFrom", ds(no))
        for c, (k, b, n) in list(out.items()):
            if n != no:
                continue
            doc.node(c, "kgo:Category")
            doc.label(c, f"{k}-{b}")
            doc.lit(c, "schema:name", b, lang="ko")
            doc.lit(c, "rdfs:comment", f"인허가 업태구분명 (글자). 코드가 없어 주소 = md5('{k}|{b}') 앞 8자리", lang="ko")
            doc.ref(c, "prov:wasDerivedFrom", ds(no))
    return df


# ───────────────────────── 11·14. 서울 업종 통계 ─────────────────────────
def seoul_cat(doc, code, name, no):
    s = iri("cat", "SEOULSVC", code)
    if s not in doc.res:
        doc.node(s, "kgo:Category")
        doc.label(s, name)
        doc.lit(s, "schema:name", name, lang="ko")
        doc.lit(s, "schema:codeValue", code)
        doc.lit(s, "rdfs:comment", "서울시 상권분석서비스 업종 (CS 코드)", lang="ko")
        doc.ref(s, "prov:wasDerivedFrom", ds(no))
    return s


def focus_svc():
    return {c for f in FOCUS.values() for c in f["seoulsvc"]}


def build_store_stats(docs):
    df = read("11_seoul_store_dong.csv")
    q = latest(df["quarter"])
    df = df[(df["quarter"] == q) & df["service_code"].isin(focus_svc())]
    doc = Doc("11_storeStats.rdf", f"11. 서울 상권분석 점포-행정동 ({q}, {GU}, {'·'.join(FOCUS)})", "백승환")
    docs.append(doc)
    for r in df.itertuples():
        s = doc.node(iri("obs", "SEOULSTORE", f"{r.adm_dong_code}-{r.service_code}-{q_compact(q)}"), "kgo:Observation", t("StoreCountObservation"))
        doc.label(s, f"{r.adm_dong_name} {r.service_name} 점포 수 {q}")
        doc.lit(s, "schema:observationDate", q)
        for col, p in [("store_cnt", "storeCount"), ("general_store_cnt", "generalStoreCount"), ("franchise_store_cnt", "franchiseStoreCount"),
                       ("open_store_cnt", "openedStoreCount"), ("close_store_cnt", "closedStoreCount"),
                       ("open_rate_pct", "openingRate"), ("close_rate_pct", "closureRate")]:
            add_num(doc, s, t(p), getattr(r, col))
        doc.ref(s, "kgo:observedAt", iri("area", "ADMINDONG", r.adm_dong_code))
        doc.ref(s, "kgo:hasCategory", seoul_cat(doc, r.service_code, r.service_name, 11))
        doc.ref(s, "prov:wasDerivedFrom", ds(11))


def build_sales(docs):
    df = read("14_seoul_sales_mapo.csv")
    if df is None:
        return False
    q = latest(df["quarter"])
    df = df[(df["quarter"] == q) & df["service_code"].isin(focus_svc())]
    doc = Doc("14_salesStats.rdf", f"14. 서울 추정매출-행정동 ({q}, {GU}, {'·'.join(FOCUS)})", "조준영")
    docs.append(doc)
    mcols = [c for c in df.columns if c.endswith("_selng_amt") or c.endswith("_selng_co")]
    for r in df.to_dict("records"):
        s = doc.node(iri("obs", "SEOULSALES", f"{r['adm_dong_code']}-{r['service_code']}-{q_compact(q)}"), "kgo:Observation", t("SalesObservation"))
        doc.label(s, f"{r['adm_dong_name']} {r['service_name']} 추정매출 {q}")
        doc.lit(s, "schema:observationDate", q)
        for c in mcols:
            name, ko = measure_name(c)
            TERMS.setdefault(name, ("prop", ko, f"서울시 추정매출 {ko} (원본 컬럼 {c.upper()}).", "kgo:Observation", "xsd:integer", "schema:value"))
            add_num(doc, s, t(name), r[c])
        doc.ref(s, "kgo:observedAt", iri("area", "ADMINDONG", r["adm_dong_code"]))
        doc.ref(s, "kgo:hasCategory", seoul_cat(doc, r["service_code"], r["service_name"], 14))
        doc.ref(s, "prov:wasDerivedFrom", ds(14))
    return True


# ───────────────────────── 12·13·15·16. 수요 (노트북 zip 있을 때) ─────────────────────────
def build_population(docs, adm_names):
    df = read("12_population_mapo.csv")
    if df is None:
        return False
    df = df[df["adm_dong_code"] != ""]
    ym = latest(df["year_month"])
    df = df[df["year_month"] == ym]
    doc = Doc("12_populationStats.rdf", f"12. 행정동 주민등록 인구 ({ym}, {GU}, 계·남·여)", "조준영",
              "나이·성별 222개 컬럼은 이번 프로토타입에 넣지 않음 (트리플 수 조절)")
    docs.append(doc)
    for r in df.itertuples():
        s = doc.node(iri("obs", "MOIS-POP", f"{r.adm_dong_code}-{ym.replace('-', '')}"), "kgo:Observation", t("PopulationObservation"))
        doc.label(s, f"{r.dong_name} 주민등록 인구 {ym}")
        doc.lit(s, "schema:observationDate", ym)
        add_num(doc, s, t("totalPopulation"), r.total)
        add_num(doc, s, t("malePopulation"), r.male)
        add_num(doc, s, t("femalePopulation"), r.female)
        doc.lit(s, "dc:identifier", r.adm_code)
        doc.ref(s, "kgo:observedAt", iri("area", "ADMINDONG", r.adm_dong_code))
        doc.ref(s, "prov:wasDerivedFrom", ds(12))
    return True


def build_sgis(docs, adm_names):
    df = read("13_sgis_dong_seoul.csv")
    if df is None:
        return False
    # SGIS 코드는 행안부 행정동 코드와 체계가 달라 그대로 이으면 엉뚱한 동에 붙는다 (위험점검 4번).
    # 마포구 행정동 이름과 SGIS 읍면동 이름이 정확히 같은 것만 잇는다. 안 맞는 것은 보고서에 남긴다.
    # 단, 가운뎃점 표기만 다른 것은 같은 이름으로 본다: 7번은 "종로1.2.3.4가동", SGIS는 "종로1·2·3·4가동" (값 추정 아님, 표기 통일)
    name2code = {n.replace(".", "·"): c for c, n in adm_names.items()}
    df = df.copy()
    df["short"] = df["dong_name"].str.split().str[-1].str.replace(".", "·", regex=False)
    sgg_guess = df[df["short"].isin(name2code)]["stat_sgg_code"].value_counts()
    sgg = sgg_guess.index[0] if len(sgg_guess) else None
    part = df[df["stat_sgg_code"] == sgg] if sgg else df.iloc[0:0]
    yr = latest(part["year"]) if len(part) else ""
    doc = Doc("13_businessStats.rdf", f"13. SGIS 사업체·종사자 ({yr}, {GU}, 이름으로 행정동 연결)", "조준영")
    docs.append(doc)
    unmatched = []
    for r in part[part["year"] == yr].itertuples():
        s = doc.node(iri("obs", "SGIS-BIZ", f"{r.stat_dong_code}-{yr}"), "kgo:Observation", t("BusinessCountObservation"))
        doc.label(s, f"{r.short} 사업체·종사자 {yr}")
        doc.lit(s, "schema:observationDate", yr)
        doc.lit(s, "dc:identifier", r.stat_dong_code)
        add_num(doc, s, t("businessCount"), r.corp_cnt)
        add_num(doc, s, "schema:numberOfEmployees", r.worker_cnt)
        if r.short in name2code:
            doc.ref(s, "kgo:observedAt", iri("area", "ADMINDONG", name2code[r.short]))
        else:
            unmatched.append(r.dong_name)
        doc.ref(s, "prov:wasDerivedFrom", ds(13))
    REPORT["13번 SGIS 이름 연결 실패"] = unmatched
    return True


def build_flow(docs):
    df = read("15_seoul_street_population_mapo.csv")
    if df is None:
        return False
    q = latest(df["quarter"])
    df = df[df["quarter"] == q]
    doc = Doc("15_footTrafficStats.rdf", f"15. 서울 길단위인구-행정동 ({q}, {GU})", "조준영")
    docs.append(doc)
    mcols = [c for c in df.columns if c.endswith("_flpop_co")]
    for r in df.to_dict("records"):
        s = doc.node(iri("obs", "SEOULFLOW", f"{r['adm_dong_code']}-{q_compact(q)}"), "kgo:Observation", t("FootTrafficObservation"))
        doc.label(s, f"{r['adm_dong_name']} 길단위인구 {q}")
        doc.lit(s, "schema:observationDate", q)
        for c in mcols:
            name, ko = measure_name(c)
            TERMS.setdefault(name, ("prop", ko, f"서울시 길단위인구 {ko} (원본 컬럼 {c.upper()}).", "kgo:Observation", "xsd:integer", "schema:value"))
            add_num(doc, s, t(name), r[c])
        doc.ref(s, "kgo:observedAt", iri("area", "ADMINDONG", r["adm_dong_code"]))
        doc.ref(s, "prov:wasDerivedFrom", ds(15))
    return True


def build_stations(docs, trade_geoms):
    df = read("16_station_all.csv")
    if df is None:
        return False
    from shapely.geometry import shape, Point
    from shapely.ops import transform
    from pyproj import Transformer
    tf = Transformer.from_crs("EPSG:4326", "EPSG:5179", always_xy=True).transform
    polys = {sec: transform(tf, shape(g)) for sec, g in trade_geoms.items()}
    NEAR_M = 500                      # 역에서 상권 경계까지 500m 이내면 nearby (교재 nearby = "반경 N m 이내")
    doc = Doc("16_stations.rdf", f"16. 서울 역사마스터 ({GU} 상권 경계에서 {NEAR_M}m 이내 역)", "조준영",
              f"역은 행정구역 코드가 없어 행정동에 직접 못 붙인다. 상권 경계까지 거리 {NEAR_M}m 이내를 kgo:nearby 로 잇는다.")
    docs.append(doc)
    for r in df.itertuples():
        if missing(r.lat) or missing(r.lng):
            continue
        p = transform(tf, Point(float(r.lng), float(r.lat)))
        near = [(sec, round(poly.distance(p), 1)) for sec, poly in polys.items() if poly.distance(p) <= NEAR_M]
        if not near:
            continue
        s = doc.node(iri("place", "SEOULMETRO", r.station_id), "kgo:Place", "schema:SubwayStation")
        doc.label(s, f"{r.name}역 ({r.line})" if not str(r.name).endswith("역") else f"{r.name} ({r.line})")
        doc.lit(s, "schema:name", r.name, lang="ko")
        doc.lit(s, "dc:identifier", r.station_id)
        doc.lit(s, "schema:containedInPlace", r.line)
        doc.lit(s, "geo:lat", r.lat, "xsd:decimal")
        doc.lit(s, "geo:long", r.lng, "xsd:decimal")
        doc.ref(s, "prov:wasDerivedFrom", ds(16))
        for sec, dist in near:
            ta = iri("place", "RONE", sec)
            doc.ref(s, "kgo:nearby", ta)
            o = doc.node(iri("obs", "NEARBY", f"SEOULMETRO{r.station_id}-RONE{sec}"), "kgo:Observation", t("ProximityLink"))
            doc.label(o, f"{r.name} ↔ 상권 {sec} 거리")
            doc.ref(o, t("linkFrom"), s)
            doc.ref(o, t("linkTo"), ta)
            doc.lit(o, t("distanceMeters"), dist, "xsd:decimal")
            doc.ref(o, "prov:wasDerivedFrom", ds(16))
    return True


# ───────────────────────── 팀 용어 · 데이터셋 노드 ─────────────────────────
def team_terms_ttl():
    lines = [f"@prefix {p}: <{u}> ." for p, u in NS.items()] + ["",
             f"<{NS[T][:-1]}> a owl:Ontology ;",
             f'    rdfs:label "team-{TEAM_NO} #shop 상권 온톨로지 (중간발표 임시판)"@ko ;',
             '    rdfs:comment "팀 번호가 정해지기 전 임시 네임스페이스. 어휘 명세 v2.2의 (임의제작) 용어를 kgo: 에서 옮김."@ko .', ""]
    used = {k for k in USED} | {"linkFrom", "linkTo", "distanceMeters"}
    for name, (kind, ko, cm, dom, rng, sup) in TERMS.items():
        if name not in used:
            continue
        if kind == "class":
            lines += [f"{T}:{name} a rdfs:Class ;", f"    rdfs:subClassOf {sup} ;"]
        else:
            lines += [f"{T}:{name} a rdf:Property ;", f"    rdfs:subPropertyOf {sup} ;", f"    rdfs:domain {dom} ;", f"    rdfs:range {rng} ;"]
        lines += [f'    rdfs:label "{ko}"@ko ;', f'    rdfs:comment "{cm}"@ko .', ""]
    return "\n".join(lines)


def datasets_doc(docs):
    d = Doc("00_datasets.rdf", "데이터셋 노드 (팀 카탈로그 datasets_team.ttl과 같은 주소 kgd:1~16)", "공통")
    titles = {1: "부동산원 임대료", 2: "부동산원 층별 임대료·효용비율", 3: "부동산원 공실률", 4: "부동산원 전환율", 5: "국토부 상업업무용 실거래가",
              6: "부동산원 상권 구획도", 7: "소진공 상가(상권)정보", 8: "소진공 상권업종 코드", 9: "휴게음식점 인허가", 10: "일반음식점 인허가",
              11: "서울 상권분석 점포-행정동", 12: "행정동 주민등록 인구", 13: "SGIS 사업체·종사자", 14: "서울 추정매출-행정동",
              15: "서울 길단위인구-행정동", 16: "서울 역사마스터"}
    for no, ti in titles.items():
        s = d.node(f"{NS['kgd']}{no}", "kgo:Dataset")
        d.label(s, f"{no}. {ti}")
    s = d.node(f"{NS['kgd']}REF-LEGALDONG", "kgo:Dataset")
    d.label(s, "행정표준코드관리시스템 법정동코드 전체자료 (참고 자료)")
    docs.insert(0, d)


# ───────────────────────── graph.json (교재 11장 실습 11-3 변환 코드 + 표시용 props) ─────────────────────────
EDGE_PREDS = {KGO.locatedIn: "locatedIn", KGO.hasCategory: "hasCategory", KGO.hostedAt: "hostedAt",
              KGO.operatedBy: "operatedBy", KGO.observedAt: "observedAt", KGO.nearby: "nearby", OWL.sameAs: "sameAs",
              GSP.sfIntersects: "sfIntersects", SKOS.broader: "broader"}
SYMMETRIC = {"nearby", "sameAs", "sfIntersects"}
SKIP_PROPS = {str(RDFS.label), str(KGO.areaCode), str(GEO.lat), str(GEO.long), str(RDF.type)}


def to_graph_json(g):
    compact = lambda u: ("kgr:" + str(u)[len(KGR):]) if str(u).startswith(KGR) else str(u)
    local = lambda u: str(u).rsplit("#", 1)[-1].rsplit("/", 1)[-1]
    rev = sorted(((u, p) for p, u in NS.items()), key=lambda x: -len(x[0]))

    def short(u):
        for base, p in rev:
            if str(u).startswith(base):
                return f"{p}:{str(u)[len(base):]}"
        return str(u)

    nodes = {}
    for s in set(g.subjects()):
        if not isinstance(s, URIRef) or not str(s).startswith(KGR):
            continue                      # kgd(데이터셋) 노드 제외 (교재 규칙 5)
        types = [local(x) for x in g.objects(s, RDF.type)]
        hub = [x for x in types if x in HUB]
        if not hub or "ProximityLink" in types:
            continue                      # 도형(geom) 노드, 거리 관측 노드는 화면에서 제외 (선이 없음)
        sub = [x for x in types if x not in HUB]
        props = {}
        if sub:
            props["subtype"] = sub[0]
        cat = g.value(s, KGO.hasCategory)
        if cat is not None and g.value(cat, RDFS.label) is not None:
            props["category"] = str(g.value(cat, RDFS.label))
        src = g.value(s, URIRef(NS["prov"] + "wasDerivedFrom"))
        if src is not None:
            props["source"] = short(src)
        for p, o in sorted(g.predicate_objects(s), key=lambda x: str(x[0])):
            if isinstance(o, Literal) and str(p) not in SKIP_PROPS:
                k = short(p)
                v = o.toPython() if o.datatype in (XSD.integer, XSD.decimal) else str(o)
                if isinstance(v, (int, float)) or hasattr(v, "as_integer_ratio"):
                    v = float(v) if not float(v).is_integer() else int(v)
                if k == "gsp:asWKT":
                    continue
                props[k] = v if k not in props else f"{props[k]} / {v}"
        label = g.value(s, RDFS.label)
        n = {"id": compact(s), "label": str(label) if label else local(s), "type": hub[0]}
        for key, val in [("areaCode", g.value(s, KGO.areaCode)), ("lat", g.value(s, GEO.lat)), ("lng", g.value(s, GEO.long))]:
            if val is not None:
                n[key] = str(val) if key == "areaCode" else float(val)
        n["props"] = props
        nodes[compact(s)] = n
    dist = {}
    for l in g.subjects(RDF.type, TEAM.ProximityLink):
        a, b, d = g.value(l, TEAM.linkFrom), g.value(l, TEAM.linkTo), g.value(l, TEAM.distanceMeters)
        if None not in (a, b, d):
            dist[frozenset((compact(a), compact(b)))] = float(d)
    edges, seen = [], set()
    for p, lab in EDGE_PREDS.items():
        for s, o in g.subject_objects(p):
            su, ou = compact(s), compact(o)
            if su not in nodes or ou not in nodes:
                continue
            key = (frozenset((su, ou)), lab) if lab in SYMMETRIC else (su, ou, lab)
            if key in seen:
                continue
            seen.add(key)
            w = 1.0
            if lab == "nearby" and frozenset((su, ou)) in dist:
                w = round(max(0.0, 1 - dist[frozenset((su, ou))] / 1000.0), 3)
            edges.append({"source": su, "target": ou, "label": lab, "weight": w})
    return {"meta": {"team": f"team-{TEAM_NO}", "track": TRACK, "generated_at": datetime.date.today().isoformat(), "triples": len(g)},
            "nodes": sorted(nodes.values(), key=lambda x: x["id"]),
            "edges": sorted(edges, key=lambda e: (e["label"], e["source"], e["target"]))}


REPORT = {}


def main():
    for d in (XMLDIR, KGDIR, WEBDIR):
        d.mkdir(parents=True, exist_ok=True)
    for old in XMLDIR.glob("*.rdf"):
        old.unlink()                              # 재실행 가능성: 매번 새로 만든다
    docs = []
    stores = read("07_sbiz_store.csv")
    build_regions(stores, docs)
    adm_names = dict(zip(stores["adm_dong_code"], stores["adm_dong_name"]))
    build_rone(docs)
    build_trades(docs)
    build_stores(stores, docs)
    build_permits(docs)
    build_store_stats(docs)
    have = {"12": build_population(docs, adm_names), "13": build_sgis(docs, adm_names), "14": build_sales(docs),
            "15": build_flow(docs)}
    gj = json.loads((INP / "06_trade_area.geojson").read_text(encoding="utf-8"))
    have["16"] = build_stations(docs, {str(f["properties"]["sec_seq"]): f["geometry"] for f in gj["features"]})
    datasets_doc(docs)
    docs.sort(key=lambda d: d.fname)

    # ① RDF/XML 쓰기 → ② rdflib 로 다시 읽기 (RDF/XML이 문법에 맞는지 검사도 겸함)
    g = Graph()
    per_file = []
    for d in docs:
        p = d.write()
        one = Graph()
        one.parse(p, format="xml")
        per_file.append((d.fname, d.owner, len(d.res), len(one), p.stat().st_size))
        g += one
    for p, u in NS.items():
        g.bind(p, u, override=True, replace=True)
    # 검사 1: 빈 값 리터럴 없음 (교재 11장 AI 함정)
    bad = [o for o in g.objects() if isinstance(o, Literal) and str(o).strip() in ("", "nan", "None")]
    assert not bad, f"빈 리터럴 {len(bad)}개"
    # 검사 2: kgr 인스턴스는 모두 출처가 있다 (geom 노드 제외)
    prov = URIRef(NS["prov"] + "wasDerivedFrom")
    no_prov = [s for s in set(g.subjects(RDF.type, None)) if str(s).startswith(KGR) and "/geom/" not in str(s) and g.value(s, prov) is None]
    assert not no_prov, f"출처 없는 인스턴스 {len(no_prov)}개: {no_prov[:3]}"
    # 검사 3: 쓴 팀 용어는 모두 정의돼 있다
    undefined = [k for k in USED if k not in TERMS]
    assert not undefined, f"정의 없는 팀 용어: {undefined}"
    # 검사 4: 끊긴 연결 (가리키는 노드가 어디에도 정의되지 않음)
    subjects = set(g.subjects())
    dangling = Counter()
    for p in (KGO.locatedIn, KGO.observedAt, KGO.hasCategory, KGO.nearby, SKOS.broader, GSP.sfIntersects):
        for o in g.objects(None, p):
            if o not in subjects:
                dangling[str(o)] += 1
    REPORT["끊긴 연결(대상 노드 없음)"] = dict(dangling)

    (KGDIR / "instances.ttl").write_text(g.serialize(format="turtle"), encoding="utf-8")
    (KGDIR / f"team-{TEAM_NO}_terms.ttl").write_text(team_terms_ttl(), encoding="utf-8")
    tg = Graph().parse(data=team_terms_ttl(), format="turtle")       # 팀 용어 파일도 문법 검사

    out = to_graph_json(g)
    (WEBDIR / "graph.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # #shop 지도 화면용 상권 경계. graph.json은 교재 형식이라 도형(WKT)을 넣지 않으므로,
    # 같은 지식그래프에서 SPARQL로 상권 → gsp:hasGeometry → gsp:asWKT 를 따로 뽑는다 (교재 12장 방식).
    geo_q = f"""PREFIX gsp: <{NS['gsp']}>
SELECT ?place ?wkt WHERE {{ ?place gsp:hasGeometry ?geom . ?geom gsp:asWKT ?wkt . }}"""
    shapes = {}
    for place, wkt in g.query(geo_q):
        ring = str(wkt).split("((", 1)[1].rsplit("))", 1)[0]
        shapes["kgr:" + str(place)[len(KGR):]] = [[float(v) for v in pt.split()] for pt in ring.split(",")]
    (WEBDIR / "kg_geometry.json").write_text(json.dumps({"query": geo_q, "shapes": dict(sorted(shapes.items()))}, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    # 노트북에서 더블클릭으로 여는 파일 (graph.json을 안에 넣음. 브라우저는 file:// 에서 fetch 를 막기 때문)
    page = (HERE / "web" / "index.html").read_text(encoding="utf-8")
    embed = "<script>window.EMBEDDED_GRAPH = " + json.dumps(out, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/") + ";</script>\n"
    page = page.replace('<script src="https://cdnjs', embed + '<script src="https://cdnjs', 1)
    if STANDALONE: (WEBDIR / "prototype_standalone.html").write_text('<!doctype html>\n<html lang="ko">\n<head>\n<meta charset="utf-8">\n'
        '<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">\n'
        '<style>body{margin:0}[hidden]{display:none!important}</style>\n</head>\n<body>\n' + page + "\n</body>\n</html>\n", encoding="utf-8")

    # 통계
    by_type = Counter()
    for s, o in g.subject_objects(RDF.type):
        if str(o).startswith(NS["kgo"]):
            by_type[str(o)[len(NS["kgo"]):]] += 1
    stats = {
        "generated_at": out["meta"]["generated_at"], "team_ns": NS[T], "schema_ns": SCHEMA_NS,
        "region_rule_pending": REGION_RULE_PENDING, "focus": list(FOCUS),
        "datasets_included": {k: v for k, v in have.items()},
        "triples_total": len(g), "team_terms_triples": len(tg),
        "instances_by_hub_class": dict(by_type),
        "files": [dict(file=f, owner=o, resources=r, triples=n, bytes=b) for f, o, r, n, b in per_file],
        "graph_json": {"nodes": len(out["nodes"]), "edges": len(out["edges"]),
                       "node_types": dict(Counter(n["type"] for n in out["nodes"])),
                       "node_subtypes": dict(Counter(n["props"].get("subtype", "-") for n in out["nodes"])),
                       "edge_labels": dict(Counter(e["label"] for e in out["edges"]))},
        "report": REPORT,
    }
    (KGDIR / "build_stats.json").write_text(json.dumps(stats, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: stats[k] for k in ("triples_total", "instances_by_hub_class", "graph_json", "datasets_included", "report")}, ensure_ascii=False, indent=1))
    for f, o, r, n, b in per_file:
        print(f"  {f:32s} {o:4s} 자원 {r:6,} 트리플 {n:7,} {b/1024:8.1f}KB")


if __name__ == "__main__":
    main()
