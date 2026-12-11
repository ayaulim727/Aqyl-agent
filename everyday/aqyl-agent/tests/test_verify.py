from pathlib import Path

import pandas as pd

from aqyl.columns import detect_columns
from aqyl.engine import build_proposal
from aqyl.planner import plan_basic
from aqyl.report import write_clean_xlsx
from aqyl.verify import verify

SAMPLE = Path(__file__).resolve().parents[1] / "sample" / "dirty_students.xlsx"


def _run(tmp_path):
    df = pd.read_excel(SAMPLE, dtype=str)
    cols = detect_columns(df)
    prop = build_proposal(df, plan_basic("найди дубликаты, исправь телефоны и ФИО"), cols)
    out = tmp_path / "clean.xlsx"
    write_clean_xlsx(df, prop.changes, out)
    return df, cols, prop, out


def test_end_to_end_ok(tmp_path):
    df, cols, prop, out = _run(tmp_path)
    rep = verify(df, out, prop.changes, cols)
    assert rep.ok, [c for c in rep.checks if not c.ok]
    assert rep.rows_before == 315 and rep.rows_after == 280
    assert rep.errors_after["duplicates_exact"] == 0 and rep.errors_after["name"] == 0
    assert rep.errors_after["phone"] == 8  # битые номера честно остаются и попадают в отчёт


def test_verifier_catches_tampering(tmp_path):
    """Проверяющий обязан поймать порчу, которую инструменты не заявляли."""
    df, cols, prop, out = _run(tmp_path)
    res = pd.read_excel(out, dtype=str)
    res.loc[3, "Класс"] = "ПОРЧА"
    res.to_excel(out, index=False)
    rep = verify(df, out, prop.changes, cols)
    assert not rep.ok
    assert any(c.code == "chk_untouched" and not c.ok for c in rep.checks)


def test_verifier_catches_lost_row(tmp_path):
    df, cols, prop, out = _run(tmp_path)
    res = pd.read_excel(out, dtype=str).iloc[:-1]
    res.to_excel(out, index=False)
    assert not verify(df, out, prop.changes, cols).ok


def test_checks_are_localized(tmp_path):
    from aqyl.i18n import check_text
    from aqyl.report import audit_markdown
    df, cols, prop, out = _run(tmp_path)
    rep = verify(df, out, prop.changes, cols)
    for c in rep.checks:
        ru, kk = check_text("ru", c.code, c.params), check_text("kk", c.code, c.params)
        assert ru != kk
    md = audit_markdown("a.xlsx", "x", "basic", prop, prop.changes, rep, "kk")
    assert "Аудит-отчёт" not in md and "аудит-есебі" in md and "Число строк" not in md
