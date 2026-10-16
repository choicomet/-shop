# 실습 4-1 : 파일 수집 — SP-01 한국부동산원 전국 17개시도 상권 구획도
# 저장소 루트(C:\github Work\#shop)에서 실행한다.
#   python week4/4-1_check_shp.py
#
# 이 데이터는 OpenAPI 가 없고 분기마다 갱신되는 SHP(ZIP) 파일이라 파일로 받는다.
#
# 받는 법 (사람이 하는 부분)
#   1. https://www.data.go.kr/data/15086933/fileData.do 의 [바로가기] → R-ONE 게시글로 이동
#      (https://www.reb.or.kr/r-one/portal/bbs/rpt/selectBulletinPage.do?bbCd=RPT&seq=3516)
#   2. 첨부 '상권구획도(업로드용).zip' 을 받는다 (SHP).  '상권구획도(2024).zip' 은 지도 그림(JPG)뿐이다
#   3. 받은 파일을 data/raw/rone_trade_area_shp.zip 이름으로 저장
#
# 이 코드가 하는 일 (받은 파일을 그대로 두고 확인만 한다)
#   · ZIP 안에 .shp .dbf .prj 가 다 있는지
#   · 구획이 몇 개인지 (.dbf 레코드 수)
#   · 좌표계가 무엇인지 (.prj 원문)
#   · 속성 컬럼 이름 (.dbf 헤더)
#   · 파일 크기와 SHA256 — 나중에 같은 파일인지 확인할 수 있게 기록해 둔다
#
# 출력  data/raw/rone_trade_area_manifest.txt

import sys
import struct
import hashlib
import pathlib
import zipfile
import datetime

ROOT     = pathlib.Path(__file__).resolve().parents[1]
ZIP_PATH = ROOT / "data" / "raw" / "rone_trade_area_shp.zip"
MANIFEST = ROOT / "data" / "raw" / "rone_trade_area_manifest.txt"

PORTAL = "https://www.data.go.kr/data/15086933/fileData.do"


def sha256(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def dbf_info(raw: bytes):
    """.dbf 헤더에서 레코드 수와 필드 이름을 읽는다 (추가 라이브러리 없이)."""
    n_records = struct.unpack("<I", raw[4:8])[0]
    header_len = struct.unpack("<H", raw[8:10])[0]
    fields = []
    pos = 32
    while pos < header_len - 1 and raw[pos] != 0x0D:
        name = raw[pos:pos + 11].split(b"\x00")[0]
        try:
            fields.append(name.decode("cp949"))
        except UnicodeDecodeError:
            fields.append(name.decode("latin-1"))
        pos += 32
    return n_records, fields


def main():
    if not ZIP_PATH.exists():
        sys.exit(
            f"파일이 없습니다: {ZIP_PATH}\n"
            f"  {PORTAL} 에서 ZIP 을 받아 위 경로·이름으로 저장해 주세요.\n"
            "  (OpenAPI 가 없는 데이터라 이 단계는 사람이 직접 받습니다.)"
        )

    size = ZIP_PATH.stat().st_size
    digest = sha256(ZIP_PATH)

    lines = [
        "SP-01 한국부동산원 전국 17개시도 상권 구획도",
        f"출처     : {PORTAL}",
        "수집 방식 : 파일 (OpenAPI 없음)",
        f"확인 시각 : {datetime.datetime.now().isoformat(timespec='seconds')}",
        f"파일     : {ZIP_PATH.name}",
        f"크기     : {size:,} bytes",
        f"SHA256   : {digest}",
        "",
    ]

    with zipfile.ZipFile(ZIP_PATH) as z:
        names = z.namelist()
        lines.append(f"ZIP 안 파일 {len(names)}개")
        for n in names:
            lines.append(f"  {n}")
        lines.append("")

        shp = [n for n in names if n.lower().endswith(".shp")]
        dbf = [n for n in names if n.lower().endswith(".dbf")]
        prj = [n for n in names if n.lower().endswith(".prj")]

        missing = [ext for ext, found in
                   ((".shp", shp), (".dbf", dbf), (".prj", prj)) if not found]
        lines.append(f"필수 구성요소 : {'모두 있음' if not missing else '없음 → ' + ', '.join(missing)}")

        if dbf:
            n_records, fields = dbf_info(z.read(dbf[0]))
            lines.append(f"구획(폴리곤) 수 : {n_records:,}")
            lines.append(f"속성 컬럼 {len(fields)}개 : {fields}")
        if prj:
            prj_text = z.read(prj[0]).decode("utf-8", errors="replace").strip()
            lines.append("")
            lines.append("좌표계 (.prj 원문)")
            lines.append(f"  {prj_text}")
            hint = ("EPSG:3857 (Web Mercator) 로 보임" if "Web_Mercator" in prj_text or "3857" in prj_text
                    else "EPSG:4326 (위경도) 로 보임" if "GCS_WGS_1984" in prj_text
                    else "원문을 보고 직접 확인할 것")
            lines.append(f"  → {hint}. 점포 좌표와 공간조인할 때 좌표계를 맞춰야 한다.")

    text = "\n".join(lines)
    MANIFEST.write_text(text, encoding="utf-8")
    print(text)
    print()
    print(f"기록 저장: {MANIFEST}")
    print("원본 ZIP 은 수정하지 않았습니다.")


if __name__ == "__main__":
    main()
