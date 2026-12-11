"""Проверка реального вызова Claude (нужен ANTHROPIC_API_KEY в .env). Запуск: python check_claude.py"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).parent / ".env")
if not os.environ.get("ANTHROPIC_API_KEY", "").strip():
    raise SystemExit("Нет ANTHROPIC_API_KEY в .env: работает только базовый режим.")
from aqyl.planner import make_plan  # noqa: E402

for phrase in ["найди дубликаты, исправь телефоны и ФИО", "қайталанатын жолдарды тап, телефондарды түзет", "какая погода?"]:
    print(phrase, "->", make_plan(phrase, True))
