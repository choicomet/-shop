# 5장 정제·전처리 — 컬럼 정제 Skill 모음 (.claude/skills/ 의 SKILL.md 와 1:1 로 대응한다)
#
# 모든 Skill 은 '원본 컬럼(문자열 Series)' 을 받아 '정제된 Series' 와 '결과 기록' 을 돌려준다.
#   결과 기록 = SkillResult(changed=값이 바뀐 칸 수, invalid=규칙에 맞지 않아 빈 값(NA)으로 보류한 칸 수, note=설명)
# 원본 Series 는 바꾸지 않는다 (복사본을 만든다). 판단이 안 되는 값은 지우지 않고 NA 로 두고 보류 건수를 센다.
#
# Skill 목록 (규칙서의 '처리' 열에 이 이름이 적힌다)
#   S01 trim_text        앞뒤 공백 제거 · 연속 공백 1칸 (이름 정규화 N1)
#   S02 code_string      코드형 값 : 숫자만 · 자릿수 검사 · (지정 시) 앞자리 0 채움
#   S03 date_iso         날짜 → YYYY-MM-DD (ISO-8601, K4)
#   S03b datetime_iso    날짜+시각 → YYYY-MM-DDThh:mm:ss
#   S04 month_iso        연월 → YYYY-MM
#   S05 quarter_iso      분기 → YYYY-Qn
#   S06 year_int         연도 → YYYY (gYear)
#   S07 number           숫자 : 쉼표·공백 제거 → 숫자, 숫자가 아니면 보류
#   S08 non_negative     음수(예: -1) → 보류 (원래 값은 보류 파일에 남김)
#   S09 coord_wgs84      좌표 → WGS84 경위도 소수점 6자리 (K2), 범위 33~39 / 124~132 검사
#   S10 name_norm        이름 정규화 N1~N6 → name_norm 컬럼 (원본 이름은 그대로)
#   S11 area_code_addr   주소 → 법정동코드 10자리 (K1, 실습 5-2)
#   S12 area_code_sgg_umd 시군구코드 5자리 + 읍면동 이름 → 법정동코드 10자리 (K1)
#   S13 category_map     업종 소분류코드 → 우리 서비스 업종(K5) · 원본 코드는 그대로 둔다
#   S14 label_fix        표기 통일 (예: '전환률' → '전환율')
#   D01 hold_missing_key 기본키가 빈 행 → 보류 파일 (행 단위)
#   D02 dedupe_latest    기본키 중복 → 기준 시각이 최신인 1건만 남기고 나머지는 보류 파일 (행 단위)
#   D03 split_multi      한 칸의 여러 값 → 한 칸에 값 하나인 긴 표 (구조)

import re
import datetime
import zipfile
import pathlib
import unicodedata
from dataclasses import dataclass

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]


@dataclass
class SkillResult:
    changed: int = 0
    invalid: int = 0
    note: str = ""


def _blank(s: pd.Series) -> pd.Series:
    return s.isna() | (s.astype("string").str.strip() == "")


def _count_changed(before: pd.Series, after: pd.Series) -> int:
    """실제 값이 바뀐 칸 수. 공백만 있던 칸(' ')이 빈 값이 된 것은 따로 센다(blank_only)."""
    b = before.astype("string").fillna("")
    b = b.mask(b.str.strip() == "", "")
    a = after.astype("string").fillna("")
    return int((b != a).sum())


def blank_only(s: pd.Series) -> int:
    """공백만 들어 있는 칸 수 (예: 국토부 실거래가의 ' ') — 정제 후 빈 값(NA)이 된다."""
    v = s.astype("string").fillna("")
    return int(((v != "") & (v.str.strip() == "")).sum())


# ── S01 ─────────────────────────────────────────────────────────
def trim_text(s: pd.Series):
    out = s.astype("string").str.replace(r"\s+", " ", regex=True).str.strip()
    out = out.mask(out == "", pd.NA)
    return out, SkillResult(changed=_count_changed(s, out), note=r"정규식 \s+ → ' ', 앞뒤 공백 제거")


# ── S02 ─────────────────────────────────────────────────────────
def code_string(s: pd.Series, length: int = None, zfill: bool = False, allow=r"\d"):
    out = s.astype("string").str.strip()
    if zfill and length:
        out = out.where(~out.str.fullmatch(r"\d+").fillna(False), out.str.zfill(length))
    pat = rf"{allow}{{{length}}}" if length else rf"{allow}+"
    ok = out.str.fullmatch(pat).fillna(False) | _blank(out)
    invalid = int((~ok).sum())
    out = out.mask(~ok, pd.NA)
    return out, SkillResult(changed=_count_changed(s, out), invalid=invalid,
                            note=f"정규식 ^{pat}$ 아니면 보류" + (" · 앞자리 0 채움" if zfill else ""))


# ── S03~S06 날짜 ────────────────────────────────────────────────
_DATE_RX = [
    (re.compile(r"^(\d{4})-(\d{1,2})-(\d{1,2})(?:[ T].*)?$"), "ymd"),
    (re.compile(r"^(\d{4})(\d{2})(\d{2})(?:\d{6})?$"), "ymd"),
    (re.compile(r"^(\d{4})[./](\d{1,2})[./](\d{1,2})\.?$"), "ymd"),
    (re.compile(r"^(\d{4})년\s*(\d{1,2})월\s*(\d{1,2})일$"), "ymd"),
    (re.compile(r"^(\d{2})\.(\d{2})\.(\d{2})$"), "yy"),          # 국토부 해제사유발생일 26.03.15
]


def date_iso(s: pd.Series, min_year=1900, max_year=None):
    max_year = max_year or pd.Timestamp.today().year
    vals = s.astype("string").str.strip()
    out, invalid = [], 0
    for v in vals.fillna(""):
        if v == "":
            out.append(pd.NA)
            continue
        iso = None
        for rx, kind in _DATE_RX:
            m = rx.match(v)
            if m:
                y, mo, d = int(m.group(1)), int(m.group(2)), int(m.group(3))
                if kind == "yy":
                    y += 2000
                try:
                    pd.Timestamp(year=y, month=mo, day=d)
                    if min_year <= y <= max_year:
                        iso = f"{y:04d}-{mo:02d}-{d:02d}"
                except ValueError:
                    pass
                break
        if iso is None:
            invalid += 1
        out.append(iso if iso else pd.NA)
    out = pd.Series(out, index=s.index, dtype="string")
    return out, SkillResult(changed=_count_changed(s, out), invalid=invalid,
                            note=f"YYYYMMDD · YYYY.MM.DD · YYYY/M/D · 'YYYY년 M월 D일' · YY.MM.DD → YYYY-MM-DD, {min_year}~{max_year}년 밖·없는 날짜는 보류")


def datetime_iso(s: pd.Series):
    """S03b 날짜+시각 → YYYY-MM-DDThh:mm:ss (시각을 버리지 않는다 — 최신 기록 고를 때 필요)"""
    v = s.astype("string").str.strip()
    m = v.str.extract(r"^(\d{4})-?(\d{2})-?(\d{2})[ T]?(\d{2}):?(\d{2}):?(\d{2})$")
    ok = m[0].notna()
    out = (m[0] + "-" + m[1] + "-" + m[2] + "T" + m[3] + ":" + m[4] + ":" + m[5]).where(ok, pd.NA).astype("string")
    invalid = int((~ok & ~_blank(v)).sum())
    return out, SkillResult(changed=_count_changed(s, out), invalid=invalid,
                            note=r"정규식 ^(\d{4})-?(\d{2})-?(\d{2})[ T]?(\d{2}):?(\d{2}):?(\d{2})$ → YYYY-MM-DDThh:mm:ss")


def month_iso(s: pd.Series):
    v = s.astype("string").str.strip()
    m = v.str.extract(r"^(\d{4})-?(\d{2})(?:-\d{2})?$")
    ok = m[0].notna() & m[1].astype("Int64").between(1, 12).fillna(False)
    out = (m[0] + "-" + m[1]).where(ok, pd.NA).astype("string")
    invalid = int((~ok & ~_blank(v)).sum())
    return out, SkillResult(changed=_count_changed(s, out), invalid=invalid, note=r"정규식 ^(\d{4})-?(\d{2}) → YYYY-MM")


def quarter_iso(s: pd.Series, source="YYYYQ"):
    """source='YYYYQ' : 20243 → 2024-Q3 / source='YYYY0Q' : R-ONE 202403 → 2024-Q3"""
    v = s.astype("string").str.strip()
    rx = r"^(\d{4})([1-4])$" if source == "YYYYQ" else r"^(\d{4})0([1-4])$"
    m = v.str.extract(rx)
    ok = m[0].notna()
    out = (m[0] + "-Q" + m[1]).where(ok, pd.NA).astype("string")
    invalid = int((~ok & ~_blank(v)).sum())
    return out, SkillResult(changed=_count_changed(s, out), invalid=invalid, note=f"정규식 {rx} → YYYY-Qn")


def year_int(s: pd.Series):
    v = s.astype("string").str.strip().str.extract(r"^(\d{4})(?:\.0+)?$")[0]
    y = pd.to_numeric(v, errors="coerce")
    # 1900년 이전·올해 이후(0000·0999·9999 등)는 실제 연도가 아니라고 보고 보류 (clean-date 규칙)
    out = v.astype("string").mask((y < 1900) | (y > datetime.date.today().year))
    invalid = int((out.isna() & ~_blank(s)).sum())
    return out, SkillResult(changed=_count_changed(s, out), invalid=invalid,
                            note=r"정규식 ^(\d{4})(\.0+)?$ → YYYY, 1900~올해 밖은 보류")


# ── S07·S08 숫자 ────────────────────────────────────────────────
def number(s: pd.Series, integer=False):
    v = s.astype("string").str.strip().str.replace(r"[,\s]", "", regex=True)
    num = pd.to_numeric(v, errors="coerce")
    invalid = int((num.isna() & ~_blank(s)).sum())
    if integer:
        whole = num.dropna() == num.dropna().round()
        out = num.astype("Float64").round().astype("Int64") if bool(whole.all()) else num.astype("Float64")
    else:
        out = num.astype("Float64")
    shown = out.map(lambda x: "" if pd.isna(x) else ("%d" % x if float(x).is_integer() else "%.15g" % x)).astype("string")
    return out, SkillResult(changed=_count_changed(s, shown), invalid=invalid,
                            note=r"정규식 [,\s] 제거 → 숫자, 숫자가 아니면 보류")


def non_negative(s: pd.Series):
    neg = s.notna() & (s < 0)
    out = s.mask(neg, pd.NA)
    return out, SkillResult(changed=int(neg.sum()), invalid=int(neg.sum()), note="음수는 실제 값이 아니라고 보고 보류(원래 값은 보류 파일)")


# ── S09 좌표 ────────────────────────────────────────────────────
def coord_wgs84(x: pd.Series, y: pd.Series, src="EPSG:4326"):
    """x·y(원본 축 순서 그대로) → (lat, lng, SkillResult). src 는 제공기관 명세에서 확인한 좌표계."""
    xv = pd.to_numeric(x.astype("string").str.strip(), errors="coerce")
    yv = pd.to_numeric(y.astype("string").str.strip(), errors="coerce")
    if src != "EPSG:4326":
        from pyproj import Transformer
        t = Transformer.from_crs(src, "EPSG:4326", always_xy=True)
        ok = xv.notna() & yv.notna()
        lng = pd.Series(pd.NA, index=x.index, dtype="Float64")
        lat = pd.Series(pd.NA, index=x.index, dtype="Float64")
        if ok.any():
            lo, la = t.transform(xv[ok].to_numpy(), yv[ok].to_numpy())
            lng[ok], lat[ok] = lo, la
    else:
        lng, lat = xv.astype("Float64"), yv.astype("Float64")
    swapped = lat.gt(100).fillna(False) & lng.between(33, 39).fillna(False)     # 위경도 뒤바뀜
    lat2, lng2 = lat.copy(), lng.copy()
    lat2[swapped], lng2[swapped] = lng[swapped], lat[swapped]
    inrange = lat2.between(33, 39).fillna(False) & lng2.between(124, 132).fillna(False)
    had = xv.notna() & yv.notna()
    invalid = int((had & ~inrange).sum())
    lat2 = lat2.where(inrange, pd.NA).round(6)
    lng2 = lng2.where(inrange, pd.NA).round(6)
    if src == "EPSG:4326":      # 변환이 없으면 '바뀐 칸' = 반올림·교환으로 값이 달라진 칸
        changed = int(((lat2.astype("Float64") != yv.astype("Float64")) | (lng2.astype("Float64") != xv.astype("Float64"))).fillna(False)[had].sum())
    else:                       # 좌표계를 바꾸면 좌표가 있는 칸은 모두 바뀐다
        changed = int(had.sum())
    return lat2, lng2, SkillResult(changed=changed, invalid=invalid,
                                   note=f"{src} → WGS84, 소수점 6자리, 위경도 뒤바뀜 {int(swapped.sum())}건 교환, 범위 밖은 보류")


# ── S10 이름 정규화 ─────────────────────────────────────────────
N4_RX = re.compile(r"\(주\)|㈜|주식회사|\(유\)|유한회사|\(재\)|재단법인|\(사\)|사단법인|농업회사법인|영농조합법인")
N3_RX = re.compile(r"\([^)]*\)|\[[^\]]*\]")


def name_norm(s: pd.Series):
    """N1 공백 정리 → N2 전각→반각(NFKC) → N3 괄호 설명 분리 → N4 법인격 제거 → N6 공백 모두 제거·소문자.
    (N5 지점명은 원본에 '지점명' 컬럼이 따로 있으면 그것을 쓰고, 이름에서 지우지 않는다)"""
    def one(v):
        if v is None or v is pd.NA or str(v).strip() == "":
            return pd.NA
        t = re.sub(r"\s+", " ", str(v)).strip()          # N1
        t = unicodedata.normalize("NFKC", t)              # N2
        t = N3_RX.sub(" ", t)                             # N3
        t = N4_RX.sub(" ", t)                             # N4
        t = re.sub(r"[\s·\-_.,]", "", t).lower()          # N6
        return t or pd.NA
    out = s.map(one).astype("string")
    diff = int((out.fillna("") != s.astype("string").fillna("")).sum())
    return out, SkillResult(changed=diff, note=r"N1 \s+→' ' · N2 NFKC · N3 \([^)]*\) 제거 · N4 법인격 제거 · N6 [\s·\-_.,] 제거 → name_norm 새 컬럼")


# ── S11·S12 법정동코드 (K1) ─────────────────────────────────────
SIDO_ALIAS = {   # 주소에 남아 있는 옛 이름·줄임말 → 법정동코드 표의 현재 이름
    "서울": "서울특별시", "부산": "부산광역시", "대구": "대구광역시", "인천": "인천광역시", "대전": "대전광역시",
    "울산": "울산광역시", "세종": "세종특별자치시", "경기": "경기도", "충북": "충청북도", "충남": "충청남도",
    "경북": "경상북도", "경남": "경상남도", "제주": "제주특별자치도", "제주도": "제주특별자치도",
    "강원": "강원특별자치도", "강원도": "강원특별자치도", "전북": "전북특별자치도", "전라북도": "전북특별자치도",
    "전남": "전남광주통합특별시", "전라남도": "전남광주통합특별시", "광주": "전남광주통합특별시",
    "광주광역시": "전남광주통합특별시",
}
_LEGAL = None


def legal_dong():
    """data/ref/bjd_code_full.zip (행정표준코드관리시스템 법정동코드 전체자료) → {이름: 코드} (존재만)"""
    global _LEGAL
    if _LEGAL is None:
        z = zipfile.ZipFile(ROOT / "data" / "ref" / "bjd_code_full.zip")
        text = z.read(z.namelist()[0]).decode("cp949")
        rows = [ln.split("\t") for ln in text.splitlines()[1:] if ln.strip()]
        _LEGAL = {name.strip(): code for code, name, status in rows if status.strip() == "존재"}
    return _LEGAL


def _norm_addr(a: str) -> list:
    a = re.sub(r"\s+", " ", a).strip()
    a = re.sub(r"\([^)]*\)", "", a).strip()
    toks = a.split(" ")
    if toks and toks[0] in SIDO_ALIAS:
        toks[0] = SIDO_ALIAS[toks[0]]
    return toks


def area_code_addr(s: pd.Series):
    """주소 앞부분을 법정동 이름과 가장 길게 맞춰 10자리 코드를 붙인다. (code, level, SkillResult)"""
    ld = legal_dong()
    lv = {1: "sido", 2: "sigungu", 3: "dong", 4: "ri"}
    codes, levels, fail = [], [], 0
    cache = {}
    for v in s.astype("string").fillna(""):
        if not v.strip():
            codes.append(pd.NA), levels.append(pd.NA)
            continue
        toks = _norm_addr(v)
        key = " ".join(toks[:5])
        if key in cache:
            c, l = cache[key]
        else:
            c = l = None
            # 시 아래 구가 있는 곳(예: 성남시 분당구)은 이름에 공백이 하나 더 있어 5토큰까지 본다
            for k in range(min(5, len(toks)), 0, -1):
                name = " ".join(toks[:k])
                if name in ld:
                    c, l = ld[name], lv.get(min(k, 4), "ri")
                    break
            cache[key] = (c, l)
        if c is None or l in ("sido",):
            fail += 1
            codes.append(pd.NA), levels.append(pd.NA)
        else:
            codes.append(c), levels.append(l)
    code = pd.Series(codes, index=s.index, dtype="string")
    level = pd.Series(levels, index=s.index, dtype="string")
    return code, level, SkillResult(changed=int(code.notna().sum()), invalid=fail,
                                    note="주소 정규화(공백·괄호·시도 옛 이름 → 현재 이름) 후 법정동 이름과 앞에서부터 최장 일치, 폐지 코드 제외, 시군구 미만 일치는 실패로 보류")


def area_code_sgg_umd(sgg: pd.Series, umd: pd.Series):
    ld = legal_dong()
    by = {}
    for name, code in ld.items():
        if code.endswith("00000") and not code.endswith("00000000"):
            continue
        last = name.split(" ")[-1]
        by.setdefault((code[:5], last), code)
    codes, fail = [], 0
    for a, b in zip(sgg.astype("string").fillna(""), umd.astype("string").fillna("")):
        c = by.get((a.strip(), b.strip().split(" ")[-1])) if a and b else None
        if c is None and a and b:
            fail += 1
        codes.append(c if c else pd.NA)
    out = pd.Series(codes, index=sgg.index, dtype="string")
    return out, SkillResult(changed=int(out.notna().sum()), invalid=fail,
                            note="시군구코드(5)가 같고 이름 끝이 읍면동명과 같은 법정동코드(존재)를 찾음, 못 찾으면 보류")


# ── S13 업종 (K5) ───────────────────────────────────────────────
_CAT = None


def category_map(s: pd.Series):
    """소상공인 업종 소분류코드 → 우리 서비스 업종(사용자_업종)·서울 매출 업종코드. 원본 코드는 그대로 둔다."""
    global _CAT
    if _CAT is None:
        d = pd.read_csv(ROOT / "shop-data" / "docs" / "업종_분류안.csv", dtype=str, encoding="utf-8-sig")
        _CAT = d.set_index("소분류코드")[["사용자_업종", "매출_업종코드"]]
    code = s.astype("string").str.strip()
    m = _CAT.reindex(code)
    user = pd.Series(m["사용자_업종"].to_numpy(), index=s.index, dtype="string")
    sales = pd.Series(m["매출_업종코드"].to_numpy(), index=s.index, dtype="string")
    unknown = int((~code.isin(_CAT.index) & code.notna()).sum())
    return user, sales, SkillResult(changed=int(user.notna().sum()), invalid=unknown,
                                    note="shop-data/docs/업종_분류안.csv(소분류 247 → 우리 업종 90) 로 매핑, 표에 없는 코드는 보류. 원본 코드 컬럼 유지")


# ── S14 표기 통일 ───────────────────────────────────────────────
def label_fix(s: pd.Series, mapping: dict):
    out = s.astype("string").replace(mapping)
    return out, SkillResult(changed=_count_changed(s, out), note="표기 통일 " + ", ".join(f"{k}→{v}" for k, v in mapping.items()))
