# 5장 정제 Agent 의 실행 틀 — 데이터셋마다 컬럼 Skill 을 적용하고 처리 건수를 모두 남긴다
#
#   원칙 1 원본 불변 : 원본은 읽기만 하고 결과는 data/clean/ (정제 사본), data/review/ (보류 행) 에 새로 쓴다
#   원칙 2 건수 기록 : 컬럼마다 '채워진 칸 → 바뀐 칸 · 보류 칸', 행 단위 규칙마다 '전 → 후' 를 기록한다
#   원칙 3 코드가 규칙서 : 이 기록으로 docs/cleaning_rules.md 와 정제율 차트를 자동으로 만든다

import json
import pathlib
import datetime

import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[2]
CLEAN = ROOT / "data" / "clean"
REVIEW = ROOT / "data" / "review"
LOGS = ROOT / "logs"


def filled(s: pd.Series) -> int:
    return int((s.notna() & (s.astype("string").str.strip() != "")).sum())


class Run:
    """데이터셋 하나의 정제 기록."""

    def __init__(self, no, ds_id, title, raw_files):
        self.no, self.id, self.title = no, ds_id, title
        self.raw_files = raw_files
        self.raw_rows = 0
        self.columns = []      # 컬럼별 결과
        self.rules = []        # 규칙서 행
        self.outputs = []      # (구분, 파일, 행 수)
        self.dropped_cols = []
        self.seq = 0
        self.started = datetime.datetime.now()

    def _rid(self):
        self.seq += 1
        return f"{self.id}-R{self.seq:02d}"

    def col(self, src, dst, skill, res, before: pd.Series, after: pd.Series = None, cond="전체"):
        """컬럼 Skill 결과를 기록한다. before = 원본 컬럼, after = 정제 컬럼"""
        from .skills import blank_only
        bo = blank_only(before) if before is not None else 0
        fb = filled(before) if before is not None else 0
        fa = filled(after) if after is not None else 0
        key = (src, dst, skill)
        for c in self.columns:          # 큰 데이터셋을 조각으로 나눠 처리할 때는 같은 규칙의 건수를 더한다
            if (c["column_raw"], c["column_clean"], c["skill"]) == key:
                c["filled_before"] += fb
                c["blank_only"] += bo
                c["changed"] += res.changed
                c["held"] += res.invalid
                c["filled_after"] += fa
                c["change_rate_pct"] = round(c["changed"] / c["filled_before"] * 100, 2) if c["filled_before"] else 0.0
                c["held_rate_pct"] = round(c["held"] / c["filled_before"] * 100, 2) if c["filled_before"] else 0.0
                for r in self.rules:
                    if r["rule_id"] == c["rule_id"]:
                        r["affected"], r["held"] = c["changed"], c["held"]
                return c["rule_id"]
        rid = self._rid()
        self.columns.append(dict(dataset_no=self.no, dataset_id=self.id, rule_id=rid, column_raw=src, column_clean=dst,
                                 skill=skill, filled_before=fb, blank_only=bo, changed=res.changed, held=res.invalid, filled_after=fa,
                                 change_rate_pct=round(res.changed / fb * 100, 2) if fb else 0.0,
                                 held_rate_pct=round(res.invalid / fb * 100, 2) if fb else 0.0, note=res.note))
        self.rules.append(dict(rule_id=rid, dataset=self.id, column=f"{src} → {dst}", condition=cond,
                               action=f"{skill}: {res.note}", affected=res.changed, held=res.invalid))
        return rid

    def rows(self, target, cond, action, before, after, held=0):
        for r in self.rules:            # 조각 처리 시 같은 행 규칙은 건수를 더한다
            if (r["column"], r["condition"], r["action"]) == (target, cond, action):
                r["affected"] += before - after
                r["held"] += held
                return r["rule_id"]
        rid = self._rid()
        self.rules.append(dict(rule_id=rid, dataset=self.id, column=target, condition=cond, action=action,
                               affected=before - after, held=held))
        return rid

    def drop(self, cols, reason):
        cols = list(dict.fromkeys(cols))          # 같은 컬럼이 두 번 들어와도 한 번만 센다
        self.dropped_cols += cols
        rid = self._rid()
        self.rules.append(dict(rule_id=rid, dataset=self.id, column=", ".join(cols), condition=reason,
                               action="정제본에서 뺌 (원본에는 그대로 있음)", affected=len(cols), held=0))

    def write(self, df: pd.DataFrame, name, kind="clean"):
        base = CLEAN if kind == "clean" else REVIEW
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8-sig")
        self.outputs.append(dict(kind=kind, file=path.relative_to(ROOT).as_posix(), rows=len(df), columns=len(df.columns)))
        return path

    def append(self, df: pd.DataFrame, name, kind="clean", first=False):
        """큰 데이터셋은 조각(chunk)마다 이어 쓴다."""
        base = CLEAN if kind == "clean" else REVIEW
        base.mkdir(parents=True, exist_ok=True)
        path = base / f"{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8-sig" if first else "utf-8", mode="w" if first else "a",
                  header=first)
        return path

    def register(self, name, rows, columns, kind="clean"):
        base = CLEAN if kind == "clean" else REVIEW
        self.outputs.append(dict(kind=kind, file=(base / f"{name}.csv").relative_to(ROOT).as_posix(),
                                 rows=rows, columns=columns))

    def save(self):
        LOGS.mkdir(parents=True, exist_ok=True)
        rec = dict(no=self.no, id=self.id, title=self.title, raw_files=self.raw_files, raw_rows=self.raw_rows,
                   outputs=self.outputs, dropped_cols=self.dropped_cols, columns=self.columns, rules=self.rules,
                   seconds=(datetime.datetime.now() - self.started).seconds,
                   written_at=datetime.datetime.now().isoformat(timespec="seconds"))
        (LOGS / f"wk05_{self.no:02d}_{self.id}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1, default=str),
                                                                 encoding="utf-8")
        clean_rows = sum(o["rows"] for o in self.outputs if o["kind"] == "clean")
        held = sum(o["rows"] for o in self.outputs if o["kind"] == "review")
        print(f"[{self.id}] 원본 {self.raw_rows:,}행 → 정제 {clean_rows:,}행 · 보류 {held:,}행 · 컬럼 규칙 {len(self.columns)}개 "
              f"({rec['seconds']}초)")
