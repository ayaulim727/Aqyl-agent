"""Планировщик: фраза пользователя -> список инструментов. Данные модель не видит и не правит."""
from __future__ import annotations

import os
import re

TOOL_ORDER = ["fix_phones", "fix_names", "find_duplicates"]

TOOL_DESCRIPTIONS = {
    "fix_phones": "Привести телефоны к единому формату +7 XXX XXX XX XX; нераспознаваемые только пометить.",
    "fix_names": "Исправить ФИО: лишние пробелы и регистр букв.",
    "find_duplicates": "Найти и удалить повторяющиеся строки (тот же телефон и похожее ФИО, допускается опечатка).",
}

KEYWORDS = {
    "fix_phones": ["телефон", "номер", "тел.", "нөмір", "телефондар", "phone"],
    "fix_names": ["фио", "имен", "имя", "фамили", "аты-жөн", "аты жөн", "есім", "тегі", "жөн"],
    "find_duplicates": ["дубл", "повтор", "одинаков", "қайталан", "көшірме", "dup"],
}

MODEL = os.environ.get("AQYL_MODEL", "claude-sonnet-5-5")


class PlannerError(Exception):
    pass


def validate_plan(names: list[str]) -> list[str]:
    unknown = [n for n in names if n not in TOOL_DESCRIPTIONS]
    if unknown:
        raise PlannerError(f"Неизвестный инструмент: {unknown}")
    return [t for t in TOOL_ORDER if t in set(names)]


def plan_basic(text: str) -> list[str]:
    t = text.lower()
    found = [tool for tool, kws in KEYWORDS.items() if any(k in t for k in kws)]
    if not found and re.search(r"(исправ|почист|очист|түзет|тазала|clean)", t):
        found = list(TOOL_ORDER)
    return validate_plan(found)


def _claude_tools() -> list[dict]:
    return [{"name": n, "description": d, "input_schema": {"type": "object", "properties": {}}}
            for n, d in TOOL_DESCRIPTIONS.items()]


SYSTEM = (
    "Ты планировщик агента для чистки таблиц. Пользователь пишет по-русски или по-казахски. "
    "Вызови только те инструменты, которые нужны для его просьбы. Не придумывай лишнего. "
    "Если просьба не про чистку таблицы или ничего не подходит, не вызывай инструменты."
)


def plan_claude(text: str, client=None) -> list[str]:
    if client is None:
        import anthropic
        client = anthropic.Anthropic()
    resp = client.messages.create(
        model=MODEL, max_tokens=512, system=SYSTEM, tools=_claude_tools(),
        messages=[{"role": "user", "content": text}],
    )
    names = [b.name for b in resp.content if getattr(b, "type", "") == "tool_use"]
    return validate_plan(names)


def make_plan(text: str, use_claude: bool, client=None) -> tuple[list[str], str]:
    """Возвращает (план, режим). При сбое API честно падает в базовый режим."""
    if not text.strip():
        raise PlannerError("EMPTY_REQUEST")
    if use_claude:
        try:
            return plan_claude(text, client), "claude"
        except PlannerError:
            raise
        except Exception:
            return plan_basic(text), "basic_fallback"
    return plan_basic(text), "basic"
