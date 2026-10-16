# 5주차 노션 페이지에 붙일 표(Notion 표 마크업)를 정제 기록에서 만든다 — 손으로 옮겨 적지 않기 위해
#   shop-data\.venv\Scripts\python.exe week5\5-4_notion_tables.py
# 출력  docs/notion_wk05_tables.md   (데이터셋 요약 · 데이터셋별 컬럼 정제 결과 표)

import json
import glob
import pathlib

ROOT = pathlib.Path(__file__).resolve().parents[1]


def esc(s):
    return str(s).replace("<", "‹").replace(">", "›").replace("~", "\\~")


def table(header, rows):
    out = ['<table fit-page-width="true" header-row="true">', "<tr>" + "".join(f"<td>{esc(h)}</td>" for h in header) + "</tr>"]
    for r in rows:
        out.append("<tr>" + "".join(f"<td>{esc(c)}</td>" for c in r) + "</tr>")
    out.append("</table>")
    return "\n".join(out)


def main():
    recs = sorted((json.loads(pathlib.Path(p).read_text(encoding="utf-8"))
                   for p in glob.glob(str(ROOT / "logs" / "wk05_[0-9][0-9]_*.json"))), key=lambda r: r["no"])
    lines = ["## 요약", table(["번호", "데이터", "원본 행", "정제 행", "보류 행", "정제 파일"], [
        [r["no"], f"{r['id']} {r['title']}", f"{r['raw_rows']:,}",
         f"{sum(o['rows'] for o in r['outputs'] if o['kind'] == 'clean' and o['file'].endswith('.csv')):,}",
         f"{sum(o['rows'] for o in r['outputs'] if o['kind'] == 'review'):,}",
         " · ".join(pathlib.Path(o['file']).name for o in r['outputs'] if o['kind'] == 'clean')] for r in recs])]
    for r in recs:
        cols = r["columns"]
        if len(cols) > 40:      # 숫자 컬럼이 수십 개인 표는 Skill 별로 묶는다
            agg = {}
            for c in cols:
                a = agg.setdefault(c["skill"], dict(n=0, fb=0, bo=0, ch=0, hd=0))
                a["n"] += 1
                a["fb"] += c["filled_before"]
                a["bo"] += c.get("blank_only", 0)
                a["ch"] += c["changed"]
                a["hd"] += c["held"]
            rows = [[f"컬럼 {a['n']}개", f"{k}", f"{a['fb']:,}", f"{a['bo']:,}", f"{a['ch']:,}",
                     f"{a['ch'] / a['fb'] * 100:.1f}%" if a["fb"] else "-", f"{a['hd']:,}"] for k, a in agg.items()]
        else:
            rows = [[f"{c['column_raw']} → {c['column_clean']}", c["skill"], f"{c['filled_before']:,}",
                     f"{c.get('blank_only', 0):,}", f"{c['changed']:,}", f"{c['change_rate_pct']}%", f"{c['held']:,}"] for c in cols]
        row_rules = [x for x in r["rules"] if not any(x["rule_id"] == c["rule_id"] for c in cols)]
        lines += [f"### {r['no']}. {r['id']} {r['title']}",
                  table(["원본 → 정제 컬럼", "Skill", "채워진 칸", "공백만→빈 값", "바뀐 칸", "정제율", "보류 칸"], rows)]
        if row_rules:
            lines += [f"- {x['rule_id']} {x['condition']} → {x['action'].split(':')[0]} (영향 {x['affected']:,} · 보류 {x['held']:,})"
                      for x in row_rules]
    (ROOT / "docs" / "notion_wk05_tables.md").write_text("\n".join(lines), encoding="utf-8")
    print(len("\n".join(lines)))


if __name__ == "__main__":
    main()
