"""GPT(또는 누구든)가 만든 정제 CSV·JSON-LD가 규칙과 같은지 확인하는 스크립트 (12/04, Claude 작성. v2 = 전국 기준결과).

쓰는 법 (저장소 맨 위에서):
    pip install pandas rdflib
    python GPT_정제_1204/검증_스크립트.py  만든_결과_폴더  [데이터이름 ...]
예: python GPT_정제_1204/검증_스크립트.py data/clean/gpt 1번_소규모_임대료 7번_상가정보_동업종점포수
    서울·경기만 만든 옛 결과를 볼 때: 맨 뒤에 --서울경기 를 붙이면 기준결과_서울경기_v1/ 과 비교해요.
    전국 7·10번 JSON-LD는 트리플이 많아(7번 약 200만) 읽는 데 몇 분 걸리고 메모리를 4GB쯤 써요.

만든_결과_폴더 안 파일 이름 = 기준결과 이름에서 "_정제결과"만 뺀 것
    예) 1번_소규모_임대료.csv, 1번_소규모_임대료.jsonld
        (16번은 16번_역_동, 16번_동_역세권 두 쌍. JSON-LD를 나눠 만들었으면 <이름>_무엇.jsonld 로 두면 모두 합쳐서 봐요)
하는 일
  1. CSV: 기준결과/<이름>_정제결과.csv 와 행 수, 칸 이름, 키, 값이 같은지
  2. JSON-LD: 기준결과 CSV로 "있어야 할 트리플"을 만들어, 만든 JSON-LD에 빠진 것·더 있는 것을 셈
결과는 화면과 <만든_결과_폴더>/검증결과.md 에 적어요. 원본·기준결과 파일은 바꾸지 않아요.
"""
import sys, os, glob, math, collections
import pandas as pd
import rdflib
from rdflib import URIRef, Literal, RDF, Namespace
from rdflib.namespace import XSD

HERE = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(HERE, '기준결과')                 # 전국 (v2, 12/04)
REF_SG = os.path.join(HERE, '기준결과_서울경기_v1')   # 서울·경기 (v1, 12/04 오전)
BASE = 'http://localhost:3333/'
S = Namespace('http://schema.org/'); D = Namespace('http://purl.org/dc/terms/')
R = Namespace('http://www.w3.org/2000/01/rdf-schema#'); K = Namespace('http://www.w3.org/2004/02/skos/core#')
KO = Namespace('http://vocab.datahub.kr/def/administrative-division/'); KS = Namespace(BASE + 'kosh/')
ALLOWED = (str(S), str(D), str(R), str(K), str(KO), str(KS), str(RDF))


def iri(v):
    return URIRef(BASE + v)


# 트리플 규칙: (주어 칸, 속성, 값 칸 또는 고정값, 형식)  형식: iri / text / int / dec / type / const / tmpl
def obs_rone(floor=False, label_col='CLS_FULLNM'):
    t = [('관측값키', RDF.type, S.Observation, 'type'), ('관측값키', D.identifier, 'STATBL_ID', 'text'),
         ('관측값키', D.issued, '분기', 'text'), ('관측값키', S.observationAbout, '대상주소', 'iri'),
         ('관측값키', S.additionalType, ('shoptype/{상가유형}'), 'tmpl'), ('관측값키', S.variableMeasured, 'ITM_NM', 'text'),
         ('관측값키', S.value, 'DTA_VAL', 'dec'), ('관측값키', S.unitText, 'UI_NM', 'text'),
         ('대상주소', RDF.type, S.Place, 'type'), ('대상주소', R.label, label_col, 'text')]
    if floor:
        t.append(('관측값키', S.floorLevel, 'CLS_NM', 'text'))
    return t


SPEC = {}
for n in ('1번_소규모_임대료', '3번_소규모_공실률', '4번_소규모_전환율', '중대형_임대료', '집합_임대료', '중대형_공실률', '집합_공실률', '중대형_전환율', '집합_전환율'):
    SPEC[n] = dict(key='관측값키', rows=None, t=obs_rone())
for n in ('2번_소규모_층별임대료', '중대형_층별임대료', '집합_층별임대료'):
    SPEC[n] = dict(key='관측값키', rows=lambda d: d[d['값상태'] == '정상'], t=obs_rone(True, 'GRP_FULLNM'))
SPEC['6부속_행정동경계'] = dict(key='동주소', rows=None, t=[
    ('동주소', RDF.type, S.AdministrativeArea, 'type'), ('동주소', KO.divisionCode, 'adm_cd2', 'text'), ('동주소', KS.sgisCode, 'adm_cd', 'text'),
    ('동주소', KO.fullName, 'adm_nm', 'text'), ('동주소', R.label, '동이름', 'text'), ('동주소', S.containedInPlace, '시군구주소', 'iri'),
    ('시군구주소', RDF.type, S.AdministrativeArea, 'type'), ('시군구주소', R.label, 'sggnm', 'text'), ('시군구주소', S.containedInPlace, '시도주소', 'iri'),
    ('시도주소', RDF.type, S.AdministrativeArea, 'type'), ('시도주소', R.label, 'sidonm', 'text')])
SPEC['6번_상권동연결'] = dict(key='연결주소', rows=None, t=[
    ('연결주소', RDF.type, KS.AreaDongLink, 'type'), ('연결주소', KS.linkDong, '동주소', 'iri'), ('연결주소', KS.linkArea, '상권주소', 'iri'),
    ('연결주소', KS.storeCountInArea, '점포수', 'int')])
SPEC['7번_상가정보_동업종점포수'] = dict(key='관측값키', rows=None, t=[
    ('관측값키', RDF.type, S.Observation, 'type'), ('관측값키', S.observationAbout, '동주소', 'iri'), ('관측값키', S.additionalType, '업종주소', 'iri'),
    ('관측값키', KS.storeCount, '점포수', 'int'), ('관측값키', D.issued, '2026Q2', 'const')])
SPEC['8번_업종코드'] = dict(key='소분류주소', rows=None, t=[
    ('소분류주소', RDF.type, K.Concept, 'type'), ('소분류주소', K.notation, '소분류코드', 'text'), ('소분류주소', K.prefLabel, '소분류명', 'text'), ('소분류주소', K.broader, '중분류주소', 'iri'),
    ('중분류주소', RDF.type, K.Concept, 'type'), ('중분류주소', K.notation, '중분류코드', 'text'), ('중분류주소', K.prefLabel, '중분류명', 'text'), ('중분류주소', K.broader, '대분류주소', 'iri'),
    ('대분류주소', RDF.type, K.Concept, 'type'), ('대분류주소', K.notation, '대분류코드', 'text'), ('대분류주소', K.prefLabel, '대분류명', 'text')])
for n in ('9번_휴게음식점_동업태수', '10번_일반음식점_동업태수'):
    SPEC[n] = dict(key='관측값키', rows=lambda d: d[d['비고'] == ''], t=[
        ('관측값키', RDF.type, S.Observation, 'type'), ('관측값키', S.observationAbout, '동주소', 'iri'), ('관측값키', S.additionalType, '업태주소', 'iri'),
        ('관측값키', KS.storeCount, '영업중수', 'int'),
        ('관측값키_최근1년', RDF.type, S.Observation, 'type'), ('관측값키_최근1년', S.observationAbout, '동주소', 'iri'),
        ('관측값키_최근1년', S.additionalType, '업태주소', 'iri'), ('관측값키_최근1년', KS.openedStoreCount, '최근1년허가수', 'int'),
        ('업태주소', RDF.type, K.Concept, 'type'), ('업태주소', K.prefLabel, '업태구분명', 'text')])
SVC = [('업종주소', RDF.type, K.Concept, 'type'), ('업종주소', K.notation, '서비스_업종_코드', 'text'), ('업종주소', K.prefLabel, '서비스_업종_코드_명', 'text')]
OBS3 = [('관측값키', RDF.type, S.Observation, 'type'), ('관측값키', S.observationAbout, '동주소', 'iri'), ('관측값키', D.issued, '분기', 'text')]
SPEC['11번_서울점포'] = dict(key='관측값키', rows=None, t=OBS3 + [('관측값키', S.additionalType, '업종주소', 'iri'),
    ('관측값키', KS.storeCount, '전체_점포_수', 'int'), ('관측값키', KS.franchiseStoreCount, '프랜차이즈_점포_수', 'int'),
    ('관측값키', KS.openedStoreCount, '개업_점포_수', 'int'), ('관측값키', KS.closedStoreCount, '폐업_점포_수', 'int')] + SVC)
SPEC['14번_서울매출'] = dict(key='관측값키', rows=None, t=OBS3 + [('관측값키', S.additionalType, '업종주소', 'iri'),
    ('관측값키', KS.salesAmount, '당월_매출_금액', 'int'), ('관측값키', KS.salesCount, '당월_매출_건수', 'int')] + SVC)
SPEC['15번_서울유동인구'] = dict(key='관측값키', rows=None, t=OBS3 + [('관측값키', KS.footTraffic, '총_유동인구_수', 'int')] + [
    ('관측값키', KS[f'time{a}to{b}FootTraffic'], f'시간대_{a}_{b}_유동인구_수', 'int') for a, b in (('00', '06'), ('06', '11'), ('11', '14'), ('14', '17'), ('17', '21'), ('21', '24'))])
SPEC['12번_주민인구'] = dict(key='동주소', rows=lambda d: d[d['비고'] == ''], t=[('동주소', KO.population, '계', 'int')])
SPEC['13번_사업체종사자'] = dict(key='adm_cd', rows=lambda d: d[d['동주소'] != ''], t=[('동주소', KS.workerCount, 'tot_worker', 'int')])
SPEC['16번_역_동'] = dict(key='역주소', rows=None, t=[
    ('역주소', RDF.type, S.SubwayStation, 'type'), ('역주소', D.identifier, 'BLDN_ID', 'text'), ('역주소', R.label, 'BLDN_NM', 'text'),
    ('역주소', S.containedInPlace, '동주소', 'iri')])
SPEC['16번_동_역세권'] = dict(key=None, rows=None, t=[('동주소', KS.nearStation, '역주소', 'iri')])
SPEC['옛동_대응표'] = dict(key=None, rows=lambda d: d[d['관계'] != '이름만 바뀜'], t=[   # 이름만 바뀐 동은 값을 새 동으로 옮겨서 옛 동 노드가 없음
    ('옛동주소', RDF.type, S.AdministrativeArea, 'type'), ('옛동주소', R.label, '옛동이름', 'text'), ('옛동주소', D.isReplacedBy, '새동주소', 'iri')])
SPEC['17번_경기카드매출'] = dict(key='관측값키', rows=None, t=[
    ('관측값키', RDF.type, S.Observation, 'type'), ('관측값키', S.observationAbout, '동주소', 'iri'), ('관측값키', S.additionalType, '업종주소', 'iri'),
    ('관측값키', KS.cardSalesAmount, '매출금액', 'dec'), ('관측값키', D.issued, '2026Q2', 'const'),
    ('업종주소', RDF.type, K.Concept, 'type'), ('업종주소', K.notation, '업종코드', 'text')])


def norm(o):
    """값 비교용: 정수는 int, 소수는 반올림, 글자는 xsd:string과 표시 없는 글자를 같게."""
    if isinstance(o, Literal):
        dt = o.datatype
        if dt in (XSD.integer, XSD.int, XSD.long):
            return ('int', int(str(o)))
        if dt in (XSD.decimal, XSD.double, XSD.float):
            return ('dec', round(float(str(o)), 6))
        return ('text' if dt in (None, XSD.string) else str(dt), str(o))
    return ('iri', str(o))


def expected(spec, d):
    out = set()
    for _, r in d.iterrows():
        for sc, p, oc, kind in spec['t']:
            sv = r.get(sc, '')
            if sv == '':
                continue
            s = iri(sv)
            if kind == 'type':
                o = ('iri', str(oc))
            elif kind == 'const':
                o = ('text', oc)
            elif kind == 'tmpl':
                o = ('iri', BASE + oc.format(**r))
            else:
                v = r.get(oc, '')
                if v == '':
                    continue
                if kind == 'iri':
                    o = ('iri', BASE + v)
                elif kind == 'int':
                    o = ('int', int(float(v)))
                elif kind == 'dec':
                    o = ('dec', round(float(v), 6))
                else:
                    o = ('text', v)
            out.add((str(s), str(p), o))
    return out


def load(path):
    ds = rdflib.Dataset()
    ds.parse(path, format='json-ld', publicID=BASE)
    g = set()
    for s, p, o, _ in ds.quads():
        g.add((str(s), str(p), norm(o)))
    return g


def check_csv(name, mine, ref, key):
    msg = []
    lack = [c for c in ref.columns if c not in mine.columns]
    more = [c for c in mine.columns if c not in ref.columns]
    if lack:
        msg.append(f'- 기준에 있는데 없는 칸(꼭 있어야 함): {lack}')
    if more:
        msg.append(f'- 기준에 없는 칸(있어도 되지만 KG에는 안 씀): {more}')
    msg.append(f'- 행 수: 기준 {len(ref):,} / 만든 것 {len(mine):,}')
    if key and key in mine.columns:
        ref, mine = ref[ref[key] != ''], mine[mine[key] != '']   # 키가 빈 행(비고 있는 행)은 키 비교에서 뺌
        a, b = set(ref[key]), set(mine[key])
        msg.append(f'- 키({key}): 기준에만 {len(a - b):,}, 만든 것에만 {len(b - a):,}' + (f' (예: {sorted(a - b)[:3]} / {sorted(b - a)[:3]})' if a != b else ''))
        m = ref.merge(mine, on=key, suffixes=('_기준', '_만든것'))
        for c in ref.columns:
            if c == key or c not in mine.columns:
                continue
            x, y = m[c + '_기준'], m[c + '_만든것']
            try:
                diff = ~((x == y) | (pd.to_numeric(x, errors='coerce').sub(pd.to_numeric(y, errors='coerce')).abs() < 1e-6))
            except Exception:
                diff = x != y
            if diff.sum():
                msg.append(f'- 칸 {c}: 값이 다른 행 {int(diff.sum()):,} (예: {m.loc[diff, [key, c + "_기준", c + "_만든것"]].head(3).values.tolist()})')
    return msg


def main():
    if len(sys.argv) < 2:
        print(__doc__); return
    global REF
    args = [a for a in sys.argv[1:] if a != '--서울경기']
    if '--서울경기' in sys.argv:
        REF = REF_SG
    folder = args[0]
    names = args[1:] or list(SPEC)
    rep = ['# 검증 결과', '', f'- 비교한 기준결과: {os.path.basename(REF)}', '']
    for n in names:
        spec = SPEC.get(n)
        if spec is None:
            rep += [f'## {n}', '- 규칙에 없는 이름이에요.', '']; continue
        refp = os.path.join(REF, n + '_정제결과.csv')
        ref = pd.read_csv(refp, dtype=str, keep_default_na=False)
        rep.append(f'## {n}')
        cp, jp = os.path.join(folder, n + '.csv'), os.path.join(folder, n + '.jsonld')
        if os.path.exists(cp):
            mine = pd.read_csv(cp, dtype=str, keep_default_na=False)
            rep += check_csv(n, mine, ref, spec['key'])
        else:
            rep.append('- CSV 없음')
        jps = sorted(set([jp] + glob.glob(os.path.join(folder, n + '_*.jsonld'))) & set(glob.glob(os.path.join(folder, '*.jsonld'))))
        if jps:   # 한 데이터를 여러 JSON-LD로 나눠 만들었으면(예: 11번_서울점포_업종노드.jsonld) 모두 합쳐서 봄
            exp = expected(spec, spec['rows'](ref) if spec['rows'] else ref)
            got = set()
            for f in jps:
                got |= load(f)
            rep.append(f'- 읽은 JSON-LD: {[os.path.basename(f) for f in jps]}')
            miss, extra = exp - got, got - exp
            bad_ns = {p for _, p, _ in got if not p.startswith(ALLOWED)}
            rep.append(f'- JSON-LD 트리플: 있어야 할 것 {len(exp):,} / 들어 있는 것 {len(got):,} / 빠진 것 {len(miss):,} / 규칙에 없는 것 {len(extra):,}')
            if miss:
                c = collections.Counter(p.split('/')[-1].split('#')[-1] for _, p, _ in miss)
                rep.append(f'  - 빠진 속성별 개수: {dict(c)}  예: {sorted(miss)[:2]}')
            if extra:
                c = collections.Counter(p.split('/')[-1].split('#')[-1] for _, p, _ in extra)
                rep.append(f'  - 규칙에 없는 속성별 개수: {dict(c)}  예: {sorted(extra)[:2]}')
            if bad_ns:
                rep.append(f'  - 정해진 접두사 주소가 아닌 속성: {sorted(bad_ns)[:5]} (https://schema.org/ 같은 오타 확인)')
            if not miss and not extra:
                rep.append('  - 규칙과 똑같아요.')
        else:
            rep.append('- JSON-LD 없음')
        rep.append('')
    text = '\n'.join(rep)
    print(text)
    with open(os.path.join(folder, '검증결과.md'), 'w', encoding='utf-8') as f:
        f.write(text)


if __name__ == '__main__':
    main()
