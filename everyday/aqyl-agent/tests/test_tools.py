import json
from pathlib import Path

import pandas as pd
import pytest

from aqyl.tools import apply_changes, find_duplicates, fix_names, fix_phones, normalize_phone

SAMPLE = Path(__file__).resolve().parents[1] / "sample"


@pytest.fixture(scope="module")
def df():
    return pd.read_excel(SAMPLE / "dirty_students.xlsx", dtype=str)


@pytest.fixture(scope="module")
def truth():
    return json.loads((SAMPLE / "ground_truth.json").read_text(encoding="utf-8"))


def test_phone_formats():
    for raw in ["87015551234", "+77015551234", "8 (701) 555-12-34", "7 701 555 12 34", "701-555-12-34"]:
        assert normalize_phone(raw) == "+7 701 555 12 34"
    assert normalize_phone("7701555") is None


def test_phones_match_truth(df, truth):
    changes, issues = fix_phones(df, "Телефон")
    out = apply_changes(df, changes)
    exp = {t["row"]: t["expected_phone"] for t in truth["rows"] if t["expected_phone"]}
    for i, row in out.iterrows():
        r = i + 2
        if r in exp:
            assert row["Телефон"] == exp[r]
    assert {i.row for i in issues} == {t["row"] for t in truth["rows"] if t["bad_phone"]}


def test_names_match_truth(df, truth):
    out = apply_changes(df, fix_names(df, "ФИО"))
    for t in truth["rows"]:
        assert out.at[t["row"] - 2, "ФИО"] == t["expected_name"]


def test_duplicates_exact(df, truth):
    found = {c.row for c in find_duplicates(df, "ФИО", "Телефон")}
    expected = {t["row"] for t in truth["rows"] if t["is_duplicate"]}
    assert found == expected  # точность и полнота = 100% на эталоне


def test_no_false_positives_on_clean_unique():
    d = pd.DataFrame({"ФИО": ["Иванов Иван", "Петров Пётр"], "Телефон": ["87015551234", "87015551234"]})
    assert find_duplicates(d, "ФИО", "Телефон") == []
