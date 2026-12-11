from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pandas as pd

from .engine import Proposal
from .i18n import check_text, tr
from .tools import Change, apply_changes
from .verify import VerifyReport


def write_clean_xlsx(df: pd.DataFrame, changes: list[Change], path: Path) -> pd.DataFrame:
    out = apply_changes(df, changes)
    out.to_excel(path, index=False)
    return out


def audit_markdown(src_name: str, request: str, mode: str, prop: Proposal,
                   applied: list[Change], rep: VerifyReport, lang: str = "ru") -> str:
    t = lambda k: tr(lang, k)  # noqa: E731
    L = [f"# {t('a_title')}", "",
         f"- {t('a_file')}: `{src_name}`", f"- {t('a_request')}: «{request}»", f"- {t('a_mode')}: {mode}",
         f"- {t('a_time')}: {datetime.now():%Y-%m-%d %H:%M}", f"- {t('a_plan')}: {', '.join(prop.plan)}", "",
         f"## {t('a_ok') if rep.ok else t('a_bad')}", ""]
    for c in rep.checks:
        L.append(f"- {'✅' if c.ok else '❌'} {check_text(lang, c.code, c.params)}")
    L += ["", f"## {t('a_errors')}", "", f"| {t('a_type')} | {t('was')} | {t('left')} |", "|---|---|---|"]
    for k, v in rep.errors_before.items():
        L.append(f"| {t('kind_' + k)} | {v} | {rep.errors_after.get(k, 0)} |")
    if prop.issues:
        L += ["", f"## {t('a_issues')}", "", f"| {t('col_row')} | {t('col_old')} | {t('col_reason')} |", "|---|---|---|"]
        L += [f"| {i.row} | {i.value} | {i.reason} |" for i in prop.issues]
    L += ["", f"## {t('a_changes')} ({len(applied)})", "",
          f"| {t('col_row')} | {t('col_col')} | {t('col_old')} | {t('col_new')} | {t('col_reason')} |", "|---|---|---|---|---|"]
    for c in applied:
        new = t("a_deleted") if c.kind == "delete_row" else c.new
        L.append(f"| {c.row} | {c.column} | {c.old} | {new} | {c.reason} |")
    return "\n".join(L) + "\n"
