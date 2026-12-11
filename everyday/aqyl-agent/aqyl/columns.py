"""Определение колонок по заголовкам и содержимому. Если не нашли, вернём None: пользователь выберет сам."""
from __future__ import annotations

import re

import pandas as pd

NAME_HEADERS = ["фио", "ф.и.о", "имя", "фамилия", "ученик", "аты-жөн", "аты жөн", "name"]
PHONE_HEADERS = ["телефон", "тел", "номер", "нөмір", "phone", "моб"]


def _find(df: pd.DataFrame, headers: list[str]) -> str | None:
    for col in df.columns:
        if any(h in str(col).lower() for h in headers):
            return col
    return None


def _phone_share(s: pd.Series) -> float:
    vals = s.dropna().astype(str)
    if vals.empty:
        return 0.0
    return vals.map(lambda v: len(re.sub(r"\D", "", v)) >= 7).mean()


def detect_columns(df: pd.DataFrame) -> dict[str, str | None]:
    phone = _find(df, PHONE_HEADERS)
    if phone is None:
        cands = [c for c in df.columns if _phone_share(df[c]) > 0.8]
        phone = cands[0] if cands else None
    name = _find(df, NAME_HEADERS)
    return {"name": name, "phone": phone}
