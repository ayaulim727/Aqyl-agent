"""Инструменты агента: детерминированный код. Модель их только выбирает, но не исполняет правки."""
from __future__ import annotations

import re
from dataclasses import dataclass, asdict
from difflib import SequenceMatcher

import pandas as pd


@dataclass(frozen=True)
class Change:
    kind: str          # "cell" | "delete_row"
    row: int           # номер строки в Excel (заголовок = 1)
    column: str
    old: str
    new: str
    reason: str
    tool: str

    def as_dict(self) -> dict:
        return asdict(self)


@dataclass(frozen=True)
class Issue:
    row: int
    column: str
    value: str
    reason: str


def _s(v) -> str:
    return "" if pd.isna(v) else str(v)


def excel_row(idx: int) -> int:
    return idx + 2


# ---------- телефоны ----------
def normalize_phone(raw: str) -> str | None:
    digits = re.sub(r"\D", "", raw)
    if len(digits) == 11 and digits[0] in "78":
        digits = digits[1:]
    elif len(digits) != 10:
        return None
    return f"+7 {digits[:3]} {digits[3:6]} {digits[6:8]} {digits[8:]}"


def fix_phones(df: pd.DataFrame, column: str) -> tuple[list[Change], list[Issue]]:
    changes, issues = [], []
    for idx, v in df[column].items():
        raw = _s(v)
        if not raw.strip():
            continue
        new = normalize_phone(raw)
        if new is None:
            issues.append(Issue(excel_row(idx), column, raw, "Номер не похож на казахстанский (нужно 10 цифр после +7), исправить нельзя"))
        elif new != raw:
            changes.append(Change("cell", excel_row(idx), column, raw, new, "Единый формат +7 XXX XXX XX XX", "fix_phones"))
    return changes, issues


# ---------- ФИО ----------
def normalize_name(raw: str) -> str:
    words = raw.split()
    out = []
    for w in words:
        out.append("-".join(p[:1].upper() + p[1:].lower() for p in w.split("-")))
    return " ".join(out)


def fix_names(df: pd.DataFrame, column: str) -> list[Change]:
    changes = []
    for idx, v in df[column].items():
        raw = _s(v)
        if not raw.strip():
            continue
        new = normalize_name(raw)
        if new != raw:
            changes.append(Change("cell", excel_row(idx), column, raw, new, "Лишние пробелы и регистр: каждое слово с заглавной буквы", "fix_names"))
    return changes


# ---------- дубликаты ----------
NAME_SIMILARITY = 0.9


def find_duplicates(df: pd.DataFrame, name_column: str, phone_column: str) -> list[Change]:
    """Дубликат: тот же валидный телефон и очень похожее ФИО (допускается опечатка).
    Остаётся первая строка, удаляются последующие."""
    groups: dict[str, list[int]] = {}
    for idx, v in df[phone_column].items():
        p = normalize_phone(_s(v))
        if p:
            groups.setdefault(p, []).append(idx)
    changes = []
    for phone, idxs in groups.items():
        kept: list[int] = []
        for idx in idxs:
            name = normalize_name(_s(df.at[idx, name_column])).lower()
            match = next((k for k in kept
                          if SequenceMatcher(None, name, normalize_name(_s(df.at[k, name_column])).lower()).ratio() >= NAME_SIMILARITY), None)
            if match is None:
                kept.append(idx)
            else:
                changes.append(Change(
                    "delete_row", excel_row(idx), name_column, _s(df.at[idx, name_column]), "",
                    f"Дубликат строки {excel_row(match)}: тот же телефон и похожее ФИО", "find_duplicates"))
    return sorted(changes, key=lambda c: c.row)


# ---------- применение ----------
def apply_changes(df: pd.DataFrame, changes: list[Change]) -> pd.DataFrame:
    out = df.copy()
    for c in changes:
        if c.kind == "cell":
            out.at[c.row - 2, c.column] = c.new
    drop = [c.row - 2 for c in changes if c.kind == "delete_row"]
    return out.drop(index=drop)
