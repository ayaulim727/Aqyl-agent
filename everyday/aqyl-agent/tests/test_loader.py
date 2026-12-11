import io

import pandas as pd
import pytest

from aqyl.loader import LoadError, load_xlsx


def _xlsx(df):
    b = io.BytesIO(); df.to_excel(b, index=False); return b.getvalue()


def test_not_xlsx():
    with pytest.raises(LoadError) as e: load_xlsx("a.csv", b"x")
    assert e.value.code == "err_not_xlsx"


def test_corrupt():
    with pytest.raises(LoadError) as e: load_xlsx("a.xlsx", b"not an excel")
    assert e.value.code == "err_corrupt"


def test_empty():
    with pytest.raises(LoadError) as e: load_xlsx("a.xlsx", _xlsx(pd.DataFrame({"ФИО": []})))
    assert e.value.code == "err_empty"


def test_blank_rows_kept_so_row_numbers_match_excel():
    df = load_xlsx("a.xlsx", _xlsx(pd.DataFrame({"ФИО": ["а", None, "б"], "Т": ["1", None, "2"]})))
    assert len(df) == 3 and df.at[2, "ФИО"] == "б"  # «б» на строке 4 в Excel = индекс 2 + 2


def test_unnamed_column_with_data_is_not_lost():
    b = io.BytesIO()
    pd.DataFrame({"ФИО": ["а"], "Телефон": ["1"], "x": ["заметка"]}).rename(columns={"x": None}).to_excel(b, index=False)
    df = load_xlsx("a.xlsx", b.getvalue())
    assert len(df.columns) == 3 and "заметка" in df.iloc[0].tolist()


def test_row_numbers_in_proposal_match_excel_with_blank_row():
    from aqyl.columns import detect_columns
    from aqyl.engine import build_proposal
    df = load_xlsx("a.xlsx", _xlsx(pd.DataFrame({"ФИО": ["Иванов Иван", None, "петров пётр"], "Телефон": ["1", None, "2"]})))
    prop = build_proposal(df, ["fix_names"], detect_columns(df))
    assert [c.row for c in prop.changes] == [4]
