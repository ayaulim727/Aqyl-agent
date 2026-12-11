from __future__ import annotations

import io

import pandas as pd

MAX_BYTES = 10 * 1024 * 1024
MAX_ROWS = 50_000


class LoadError(Exception):
    """code — ключ сообщения в i18n."""
    def __init__(self, code: str):
        super().__init__(code)
        self.code = code


def load_xlsx(name: str, data: bytes) -> pd.DataFrame:
    """Читает первый лист. Ничего не выбрасывает: пустые строки остаются на месте, чтобы номера строк
    в отчёте совпадали с Excel, а колонки без заголовка с данными не терялись."""
    if not name.lower().endswith(".xlsx"):
        raise LoadError("err_not_xlsx")
    if len(data) > MAX_BYTES:
        raise LoadError("err_too_big")
    try:
        df = pd.read_excel(io.BytesIO(data), dtype=str)
    except Exception:
        raise LoadError("err_corrupt")
    # полностью пустые колонки без заголовка (хвост листа) безопасно убрать: в них нет данных
    keep = [c for c in df.columns if not (str(c).startswith("Unnamed") and df[c].isna().all())]
    df = df[keep]
    if df.dropna(how="all").empty or len(df.columns) == 0:
        raise LoadError("err_empty")
    if len(df) > MAX_ROWS:
        raise LoadError("err_too_many_rows")
    return df.reset_index(drop=True)  # индекс = позиция строки в файле (строка Excel = индекс + 2)
