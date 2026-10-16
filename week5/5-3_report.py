# 실습 5-3 : 정제 결과 정리 — 규칙서 · 컬럼별 결과표 · 정제율 차트 · Skill/Agent 목록 · 정제 후 카탈로그
# 저장소 루트(C:/github Work/#shop)에서 실행한다 (5-1_clean_run.py 다음).
#   shop-data\.venv\Scripts\python.exe week5\5-3_report.py
#
# 입력  logs/wk05_*.json (5-1 이 남긴 처리 건수), .claude/skills/*/SKILL.md, .claude/agents/*.md, data/datasets_team.csv
# 출력  docs/cleaning_rules.md          정제 규칙서 (규칙ID | 대상 컬럼 | 조건 | 처리 | 영향 건수 | 보류)
#       docs/skills_agents.md           만든 Skill · Agent 목록 (정규표현식 포함)
#       logs/wk05_clean_log.csv         규칙별 건수
#       logs/wk05_column_results.csv    데이터셋별·컬럼별 정제 수행 결과
#       docs/charts/wk05_00_rows.png    데이터셋별 원본 · 정제 · 보류 행 수
#       docs/charts/wk05_NN_<ID>.png    데이터셋별 컬럼 정제율(바뀐 칸 %) · 보류율
#       data/datasets_clean.csv         정제 후 행 수로 갱신한 카탈로그 (4-3 원본 기준 카탈로그는 그대로 둔다)

import re
import json
import glob
import pathlib
import datetime

import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parents[1]
LOGS, DOCS = ROOT / "logs", ROOT / "docs"
CHARTS = DOCS / "charts"
plt.rcParams["font.family"] = "Malgun Gothic"
plt.rcParams["axes.unicode_minus"] = False

# 카탈로그(원본 기준) 번호 ↔ 정제 데이터셋 ID
LINKING = {1: "K4", 2: "K4", 3: "K4", 4: "K4", 5: "K1;K4", 6: "K2;K4", 7: "K1;K2;K3;K5", 8: "K5", 9: "K1;K2;K3;K4",
           10: "K1;K2;K3;K4", 11: "K1;K4;K5", 12: "K1;K4", 13: "K1;K4", 14: "K1;K4;K5", 15: "K1;K4", 16: "K2"}


def load():
    recs = [json.loads(pathlib.Path(p).read_text(encoding="utf-8")) for p in sorted(glob.glob(str(LOGS / "wk05_[0-9][0-9]_*.json")))]
    return sorted(recs, key=lambda r: r["no"])


def rows_of(r, kind):
    return sum(o["rows"] for o in r["outputs"] if o["kind"] == kind and o["file"].endswith(".csv"))


def chart_rows(recs, name="wk05_00_rows.png", title="5장 정제 — 데이터셋별 원본 · 정제 · 보류 행 수"):
    names = [f"{r['no']}. {r['id']}" for r in recs]
    raw = [r["raw_rows"] for r in recs]
    cl = [rows_of(r, "clean") for r in recs]
    rv = [rows_of(r, "review") for r in recs]
    h = max(3.4, 0.37 * len(recs) + 0.9)
    fig, ax = plt.subplots(figsize=(11, h))
    y = range(len(recs))
    ax.barh([i + 0.27 for i in y], raw, height=0.27, label="원본 행", color="#9aa5b1")
    ax.barh(list(y), cl, height=0.27, label="정제 행(나눈 표 합)", color="#2f6fb3")
    ax.barh([i - 0.27 for i in y], rv, height=0.27, label="보류 행(data/review)", color="#d9822b")
    ax.set_yticks(list(y), names)
    ax.invert_yaxis()
    ax.set_xscale("log")
    ax.set_xlabel("행 수 (로그 눈금)")
    ax.set_title(title)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1 - 0.75 / h), ncol=3, frameon=False)   # 막대를 가리지 않게 아래로
    fig.tight_layout()
    p = CHARTS / name
    fig.savefig(p, dpi=130)
    plt.close(fig)
    return p


def chart_columns(r):
    c = pd.DataFrame(r["columns"])
    if c.empty:
        return None
    if len(c) > 40:     # 숫자 컬럼이 수십 개인 표(매출·길단위인구)는 Skill 별로 묶어 보여 준다
        g = c.groupby("skill").agg(filled_before=("filled_before", "sum"), changed=("changed", "sum"), held=("held", "sum"),
                                   blank_only=("blank_only", "sum"),
                                   n=("column_clean", "size")).reset_index()
        g["label"] = g["skill"] + " (" + g["n"].astype(str) + "개 컬럼)"
        c = g
    else:
        c["label"] = c["column_clean"] + "  ← " + c["skill"]
    c["change"] = (c["changed"] / c["filled_before"].where(c["filled_before"] > 0) * 100).fillna(0).clip(upper=100)
    c["heldp"] = (c["held"] / c["filled_before"].where(c["filled_before"] > 0) * 100).fillna(0)
    tot = (c["filled_before"] + c["blank_only"])
    c["blankp"] = (c["blank_only"] / tot.where(tot > 0) * 100).fillna(0)
    fig, ax = plt.subplots(figsize=(10, max(3, 0.38 * len(c) + 1.2)))
    y = range(len(c))
    ax.barh([i + 0.27 for i in y], c["change"], height=0.27, label="정제율(값이 바뀐 칸 %, 새로 만든 컬럼은 채운 칸 %)", color="#2f6fb3")
    ax.barh(list(y), c["blankp"], height=0.27, label="공백만 있던 칸(' ') → 빈 값 %", color="#9aa5b1")
    ax.barh([i - 0.27 for i in y], c["heldp"], height=0.27, label="보류율(규칙에 안 맞아 비운 칸 %)", color="#d9822b")
    for i, (ch, bp, hp) in enumerate(zip(c["change"], c["blankp"], c["heldp"])):
        ax.text(ch + 0.5, i + 0.27, f"{ch:.1f}", va="center", fontsize=7)
        if bp:
            ax.text(bp + 0.5, i, f"{bp:.1f}", va="center", fontsize=7, color="#5a6570")
        if hp:
            ax.text(hp + 0.5, i - 0.27, f"{hp:.2f}", va="center", fontsize=7, color="#a35a12")
    ax.set_yticks(list(y), c["label"], fontsize=8)
    ax.invert_yaxis()
    ax.set_xlim(0, 110)
    ax.set_xlabel("% (채워진 원본 칸 기준)")
    ax.set_title(f"{r['no']}. {r['id']} {r['title']} — 컬럼별 정제 결과")
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.06 - 0.6 / max(3, 0.38 * len(c) + 1.2)), ncol=3, fontsize=8)
    fig.tight_layout()
    p = CHARTS / f"wk05_{r['no']:02d}_{r['id']}.png"
    fig.savefig(p, dpi=120)
    plt.close(fig)
    return p


def skill_list():
    out = ["# 5장 정제 Skill · Agent 목록", "",
           f"- 작성 {datetime.date.today().isoformat()} · 정의 파일 `.claude/skills/*/SKILL.md`, `.claude/agents/*.md`",
           "- 실제 처리 코드 `week5/cleaning/skills.py`(Skill) · `week5/cleaning/datasets.py`(Agent 의 컬럼 → Skill 지정)", "",
           "## Skill", "", "| Skill | 설명 | 규칙 번호 | 쓰는 정규표현식 |", "|---|---|---|---|"]
    for p in sorted((ROOT / ".claude" / "skills").glob("clean-*/SKILL.md")):
        t = p.read_text(encoding="utf-8")
        name = re.search(r"^name:\s*(.+)$", t, re.M).group(1).strip()
        desc = re.search(r'^description:\s*"?(.+?)"?$', t, re.M).group(1).strip()
        rules = ", ".join(sorted(set(re.findall(r"\b[SD]\d{2}\b", t))))
        rx = sorted(set(re.findall(r"`(\^[^`]+|\\s\+|\[,\\s\]|\\\([^`]*)`", t)))[:6]
        out.append(f"| `{name}` | {desc.split('—', 1)[-1].strip()[:140]} | {rules} | {' · '.join('`' + x.replace('|', '¦') + '`' for x in rx)} |")
    out += ["", "## Agent", "", "| Agent | 맡은 일 |", "|---|---|"]
    for p in sorted((ROOT / ".claude" / "agents").glob("*.md")):
        t = p.read_text(encoding="utf-8")
        name = re.search(r"^name:\s*(.+)$", t, re.M).group(1).strip()
        desc = re.search(r'^description:\s*"?(.+?)"?$', t, re.M).group(1).strip()
        out.append(f"| `{name}` | {desc} |")
    (DOCS / "skills_agents.md").write_text("\n".join(out), encoding="utf-8")


def main():
    CHARTS.mkdir(parents=True, exist_ok=True)
    recs = load()
    cols = pd.DataFrame([c for r in recs for c in r["columns"]])
    rules = pd.DataFrame([dict(dataset_no=r["no"], **x) for r in recs for x in r["rules"]])
    cols.to_csv(LOGS / "wk05_column_results.csv", index=False, encoding="utf-8-sig")
    rules.to_csv(LOGS / "wk05_clean_log.csv", index=False, encoding="utf-8-sig")

    summary = []
    for r in recs:
        summary.append(dict(no=r["no"], id=r["id"], title=r["title"], raw=r["raw_rows"], clean=rows_of(r, "clean"),
                            review=rows_of(r, "review"), files=", ".join(pathlib.Path(o["file"]).name for o in r["outputs"] if o["kind"] == "clean"),
                            keys=LINKING.get(r["no"], "")))
    md = ["# 정제 규칙서 (P4 · 5장)", "", f"- 작성일: {datetime.date.today().isoformat()}",
          "- 원칙: 원본(data/raw · shop-data/raw · data/raw/team_received) 불변, 정제 사본은 data/clean/, 보류 행은 data/review/",
          "- 건수: 모든 컬럼 규칙의 '바뀐 칸 · 보류 칸', 행 규칙의 '줄어든 행 · 보류 행' 을 logs/ 에 남김 (영향 0 인 규칙도 남김)",
          "- 4-2 점검 보고서: data/check/4-2_check_report.md (문제를 찾은 곳) → 이 규칙서 (문제를 고친 곳)", "",
          "## 데이터셋 요약", "", "| 번호 | ID | 데이터 | 원본 행 | 정제 행 | 보류 행 | 연결키 | 정제 파일 |", "|---|---|---|---|---|---|---|---|"]
    for s in summary:
        md.append(f"| {s['no']} | {s['id']} | {s['title']} | {s['raw']:,} | {s['clean']:,} | {s['review']:,} | {s['keys']} | {s['files']} |")
    md += ["", "> 정제 행이 원본보다 적은데 보류가 그만큼 없는 표는 '펼치기(긴 → 넓은)'로 행이 합쳐진 경우다(부동산원 층별 등). "
           "정제 행이 원본보다 많은 표는 한 표를 둘로 나눈 경우다(SGIS 읍면동 + 시군구 합계, 구획도 상권 + 조사유형).", "",
           "## 규칙 목록", "", "| 규칙ID | 대상 컬럼 | 조건 | 처리 | 영향 건수 | 보류 |", "|---|---|---|---|---|---|"]
    for _, x in rules.iterrows():
        md.append(f"| {x['rule_id']} | `{x['column']}` | {x['condition']} | {str(x['action']).replace('|', '¦')} | {int(x['affected']):,} | {int(x['held']):,} |")
    (DOCS / "cleaning_rules.md").write_text("\n".join(md), encoding="utf-8")

    chart_rows(recs)
    chart_rows([r for r in recs if r["no"] <= 6], "wk05_00_rows_cost_space.png", "5장 정제 — 비용·공간 6종 원본 · 정제 · 보류 행 수")
    for r in recs:
        chart_columns(r)
    skill_list()

    # 정제 후 카탈로그 (교재 5-3 체크리스트: datasets.csv 의 row_count 를 정제 후 건수로)
    team = ROOT / "data" / "datasets_team.csv"
    if team.exists():
        cat = pd.read_csv(team, dtype=str, encoding="utf-8-sig")
        by_no = {s["no"]: s for s in summary}
        rows = []
        for _, c in cat.iterrows():
            s = by_no.get(int(c["dataset_id"]))
            c = c.copy()
            if s:
                c["notes"] = f"5장 정제 후 {s['clean']:,}행 (원본 {s['raw']:,} · 보류 {s['review']:,}) · 정제 파일 {s['files']}. " + c["notes"]
                c["row_count"] = str(s["clean"])
            rows.append(c)
        pd.DataFrame(rows).to_csv(ROOT / "data" / "datasets_clean.csv", index=False, encoding="utf-8-sig")
    print(pd.DataFrame(summary)[["no", "id", "raw", "clean", "review"]].to_string(index=False))
    print(f"규칙 {len(rules)}개 · 컬럼 결과 {len(cols)}행 · 차트 {len(list(CHARTS.glob('wk05_*.png')))}개")


if __name__ == "__main__":
    main()
