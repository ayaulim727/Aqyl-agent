"""Независимая проверка результата. Читает готовый XLSX с диска и НЕ использует код инструментов:
свои регулярные выражения и своё сравнение. Так ошибка в инструменте не скроет сама себя."""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from .tools import Change

PHONE_RE = re.compile(r"^\+7 \d{3} \d{3} \d{2} \d{2}$")
NAME_RE = re.compile(r"^\S+( \S+)*$")


@dataclass
class Check:
    code: str          # ключ шаблона в i18n (chk_*)
    ok: bool
    params: dict


@dataclass
class VerifyReport:
    checks: list[Check]
    rows_before: int
    rows_after: int
    errors_before: dict[str, int]
    errors_after: dict[str, int]

    @property
    def ok(self) -> bool:
        return all(c.ok for c in self.checks)


def _txt(v) -> str:
    return "" if pd.isna(v) else str(v)


def count_errors(df: pd.DataFrame, cols: dict[str, str | None]) -> dict[str, int]:
    res: dict[str, int] = {}
    if cols.get("phone"):
        res["phone"] = sum(1 for v in df[cols["phone"]] if _txt(v).strip() and not PHONE_RE.match(_txt(v)))
    if cols.get("name"):
        def bad(v: str) -> bool:
            if not v.strip():
                return False
            if not NAME_RE.match(v):
                return True
            return any(w != w[:1].upper() + w[1:].lower() and "-" not in w for w in v.split())
        res["name"] = sum(1 for v in df[cols["name"]] if bad(_txt(v)))
    if cols.get("phone") and cols.get("name"):
        seen, dups = set(), 0
        for n, p in zip(df[cols["name"]], df[cols["phone"]]):
            k = (_txt(n).strip().lower(), re.sub(r"\D", "", _txt(p)))
            if k[1] and k in seen:
                dups += 1
            seen.add(k)
        res["duplicates_exact"] = dups
    return res


def verify(original: pd.DataFrame, result_path: Path, changes: list[Change],
           cols: dict[str, str | None]) -> VerifyReport:
    result = pd.read_excel(result_path, dtype=str)
    checks: list[Check] = []
    deleted = {c.row for c in changes if c.kind == "delete_row"}
    edited = {(c.row, c.column): c.new for c in changes if c.kind == "cell"}

    exp = len(original) - len(deleted)
    checks.append(Check("chk_rows", len(result) == exp,
                        {"before": len(original), "deleted": len(deleted), "after": len(result), "expected": exp}))
    checks.append(Check("chk_cols", list(result.columns) == list(original.columns),
                        {"cols": ", ".join(map(str, result.columns))}))

    survivors = [i for i in range(len(original)) if i + 2 not in deleted]
    touched_unexpected, mismatched = 0, 0
    if len(result) == len(survivors):
        for pos, i in enumerate(survivors):
            for col in original.columns:
                before = _txt(original.at[i, col])
                after = _txt(result.iloc[pos][col])
                key = (i + 2, col)
                if key in edited:
                    if after != edited[key]:
                        mismatched += 1
                elif after != before:
                    touched_unexpected += 1
    checks.append(Check("chk_untouched", touched_unexpected == 0, {"n": touched_unexpected}))
    checks.append(Check("chk_exact", mismatched == 0, {"bad": mismatched, "total": len(edited)}))

    eb, ea = count_errors(original, cols), count_errors(result, cols)
    for k in eb:
        checks.append(Check("chk_errors", ea.get(k, 0) <= eb[k],
                            {"kind": k, "before": eb[k], "after": ea.get(k, 0)}))
    return VerifyReport(checks, len(original), len(result), eb, ea)
