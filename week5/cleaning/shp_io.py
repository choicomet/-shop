# SP-01 상권 구획도 SHP 를 추가 라이브러리 없이 읽는 도우미 (5장 정제 clean_shp 에서 쓴다)
#   read_dbf / read_shp : ZIP 안 .dbf·.shp 바이트 → 속성 레코드 · 폴리곤 링
#   area_and_centroid   : EPSG:5179 좌표로 면적과 면적 가중 중심
#   TO_4326 · TO_5179 · FROM_5179 : 좌표계 변환기 (원본은 EPSG:3857)

import sys
import struct

from pyproj import Transformer

TO_4326 = Transformer.from_crs("EPSG:3857", "EPSG:4326", always_xy=True)
TO_5179 = Transformer.from_crs("EPSG:3857", "EPSG:5179", always_xy=True)
FROM_5179 = Transformer.from_crs("EPSG:5179", "EPSG:4326", always_xy=True)


def read_dbf(raw: bytes, enc: str):
    n = struct.unpack("<I", raw[4:8])[0]
    header_len = struct.unpack("<H", raw[8:10])[0]
    rec_len = struct.unpack("<H", raw[10:12])[0]
    fields, pos = [], 32
    while raw[pos] != 0x0D:
        fields.append((raw[pos:pos + 11].split(b"\x00")[0].decode("latin-1"), raw[pos + 16]))
        pos += 32
    recs = []
    for i in range(n):
        r = raw[header_len + i * rec_len: header_len + (i + 1) * rec_len]
        if r[:1] == b"*":          # 삭제 표시된 레코드
            continue
        p, d = 1, {}
        for name, length in fields:
            d[name] = r[p:p + length].decode(enc).strip()
            p += length
        recs.append(d)
    return [f for f, _ in fields], recs


def read_shp(raw: bytes):
    """Polygon(5) 레코드만 읽어 [(링 목록)] 을 돌려준다. 링 = [(x, y), …]"""
    shape_type = struct.unpack("<i", raw[32:36])[0]
    if shape_type not in (5, 15, 25):
        sys.exit(f"폴리곤 SHP 가 아닙니다 (shape type {shape_type})")
    shapes, pos = [], 100
    while pos < len(raw):
        _, length = struct.unpack(">ii", raw[pos:pos + 8])
        body = raw[pos + 8: pos + 8 + length * 2]
        pos += 8 + length * 2
        st = struct.unpack("<i", body[:4])[0]
        if st == 0:
            shapes.append([])
            continue
        n_parts, n_points = struct.unpack("<ii", body[36:44])
        parts = list(struct.unpack(f"<{n_parts}i", body[44:44 + 4 * n_parts]))
        pts_off = 44 + 4 * n_parts
        pts = [struct.unpack("<dd", body[pts_off + 16 * i: pts_off + 16 * (i + 1)]) for i in range(n_points)]
        parts.append(n_points)
        shapes.append([pts[parts[i]:parts[i + 1]] for i in range(n_parts)])
    return shapes


def signed_area(ring):
    return sum(x1 * y2 - x2 * y1 for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / 2


def area_and_centroid(rings_5179):
    """링 부호를 그대로 더해 구멍을 뺀 면적과 면적 가중 중심 (EPSG:5179 좌표)."""
    total, cx, cy = 0.0, 0.0, 0.0
    for ring in rings_5179:
        a = signed_area(ring)
        if a == 0:
            continue
        x = sum((x1 + x2) * (x1 * y2 - x2 * y1) for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / (6 * a)
        y = sum((y1 + y2) * (x1 * y2 - x2 * y1) for (x1, y1), (x2, y2) in zip(ring, ring[1:] + ring[:1])) / (6 * a)
        total += a
        cx += a * x
        cy += a * y
    if total == 0:
        return 0.0, None, None
    return abs(total), cx / total, cy / total


