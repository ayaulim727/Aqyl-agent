"""Сборка предложения правок из плана. Ничего не применяет, пока пользователь не нажал «Применить»."""
from __future__ import annotations

from dataclasses import dataclass, field

import pandas as pd

from . import tools
from .tools import Change, Issue


class ColumnsMissing(Exception):
    def __init__(self, missing: list[str]):
        super().__init__(", ".join(missing))
        self.missing = missing


@dataclass
class Proposal:
    plan: list[str]
    changes: list[Change] = field(default_factory=list)
    issues: list[Issue] = field(default_factory=list)


NEEDS = {
    "fix_phones": ["phone"],
    "fix_names": ["name"],
    "find_duplicates": ["name", "phone"],
}


def build_proposal(df: pd.DataFrame, plan: list[str], cols: dict[str, str | None]) -> Proposal:
    missing = sorted({k for t in plan for k in NEEDS[t] if not cols.get(k)})
    if missing:
        raise ColumnsMissing(missing)
    prop = Proposal(plan=plan)
    for t in plan:
        if t == "fix_phones":
            ch, iss = tools.fix_phones(df, cols["phone"])
            prop.changes += ch
            prop.issues += iss
        elif t == "fix_names":
            prop.changes += tools.fix_names(df, cols["name"])
        elif t == "find_duplicates":
            prop.changes += tools.find_duplicates(df, cols["name"], cols["phone"])
    deleted = {c.row for c in prop.changes if c.kind == "delete_row"}
    # правки ячеек в удаляемых строках бессмысленны: убираем, чтобы счётчики были честными
    prop.changes = [c for c in prop.changes if c.kind == "delete_row" or c.row not in deleted]
    prop.issues = [i for i in prop.issues if i.row not in deleted]
    return prop
