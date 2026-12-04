# -*- coding: utf-8 -*-
# 여러 스크립트가 같이 쓰는 함수 (행정동 경계 읽기, 점 → 동 찾기, 7번 점포 읽기)
# 필요한 것: pip install pandas shapely pyproj pyshp
import json, zipfile, io, warnings
warnings.filterwarnings("ignore", category=DeprecationWarning)
import pandas as pd
from shapely.geometry import shape, Point
from shapely.strtree import STRtree

BOUNDARY = "shop-data/raw/boundary/HangJeongDong_ver20260701.geojson"
SBIZ_ZIP = "shop-data/raw/sbiz/소상공인시장진흥공단_상가(상권)정보_20260630.zip"
OUT_DIR = "data/clean/openrefine/입력"


def load_dongs(path=BOUNDARY):
    """서울(11)·경기(41) 행정동 1,029개: 동코드8 목록과 다각형"""
    g = json.load(open(path, encoding="utf-8"))
    feats = [f for f in g["features"] if f["properties"]["sido"] in ("11", "41")]
    codes = [f["properties"]["adm_cd2"][:8] for f in feats]
    geoms = [shape(f["geometry"]) for f in feats]
    return codes, geoms


class DongFinder:
    """위경도(경도 x, 위도 y)가 어느 행정동 안인지 찾음. 못 찾으면 빈 글자."""
    def __init__(self, codes, geoms):
        self.codes, self.geoms = codes, geoms
        self.tree = STRtree(geoms)

    def find_many(self, xs, ys):
        out = [""] * len(xs)
        pts, idx = [], []
        for i, (x, y) in enumerate(zip(xs, ys)):
            try:
                x, y = float(x), float(y)
            except (TypeError, ValueError):
                continue
            if x != x or y != y:  # NaN
                continue
            pts.append(Point(x, y)); idx.append(i)
        if pts:
            p, g = self.tree.query(pts, predicate="within")
            for a, b in zip(p, g):
                out[idx[a]] = self.codes[b]
        return out


def zip_name(info):
    """zip 안 파일 이름의 한글 깨짐 풀기"""
    if info.flag_bits & 0x800:
        return info.filename
    try:
        return info.filename.encode("cp437").decode("cp949")
    except (UnicodeEncodeError, UnicodeDecodeError):
        return info.filename


def read_sbiz(cols, path=SBIZ_ZIP):
    """7번 상가정보 zip에서 서울·경기 파일 2개만 읽음 (cols 칸만)"""
    z = zipfile.ZipFile(path)
    parts = []
    for info in z.infolist():
        n = zip_name(info)
        if n.endswith(".csv") and ("_서울_" in n or "_경기_" in n):
            df = pd.read_csv(z.open(info), usecols=cols, dtype=str, keep_default_na=False)
            df["원본파일"] = "서울" if "_서울_" in n else "경기"
            parts.append(df)
    return pd.concat(parts, ignore_index=True)


def fix_store_dong(st, finder, valid):
    """7번 행정동코드가 2026 경계 1,029개에 없으면 좌표로 다시 찾음"""
    st["동코드8"] = st["행정동코드"].str[:8]
    bad = ~st["동코드8"].isin(valid)
    if bad.any():
        st.loc[bad, "동코드8"] = finder.find_many(st.loc[bad, "경도"].tolist(), st.loc[bad, "위도"].tolist())
    return int(bad.sum())
