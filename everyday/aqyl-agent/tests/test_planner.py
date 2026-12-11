import pandas as pd
import pytest

from aqyl.columns import detect_columns
from aqyl.planner import PlannerError, make_plan, plan_basic, plan_claude, validate_plan


@pytest.mark.parametrize("text,expected", [
    ("найди дубликаты, исправь телефоны и ФИО", ["fix_phones", "fix_names", "find_duplicates"]),
    ("қайталанатын жолдарды тап, телефон нөмірлерін түзет", ["fix_phones", "find_duplicates"]),
    ("только телефоны", ["fix_phones"]),
    ("почисти таблицу", ["fix_phones", "fix_names", "find_duplicates"]),
    ("какая сегодня погода", []),
])
def test_basic(text, expected):
    assert plan_basic(text) == expected


def test_unknown_tool_rejected():
    with pytest.raises(PlannerError):
        validate_plan(["drop_database"])


def test_empty_request():
    with pytest.raises(PlannerError):
        make_plan("   ", use_claude=False)


class _Block:
    def __init__(self, name): self.type, self.name = "tool_use", name


class FakeClient:
    def __init__(self, names): self._n = names; self.messages = self
    def create(self, **kw):
        assert kw["tools"], "инструменты должны быть переданы"
        return type("R", (), {"content": [_Block(n) for n in self._n]})()


def test_claude_plan_with_fake_client():
    assert plan_claude("x", FakeClient(["find_duplicates", "fix_phones"])) == ["fix_phones", "find_duplicates"]


def test_claude_hallucinated_tool_rejected():
    with pytest.raises(PlannerError):
        plan_claude("x", FakeClient(["delete_everything"]))


def test_api_failure_falls_back_to_basic():
    class Boom:
        messages = None
        def __init__(self): self.messages = self
        def create(self, **kw): raise RuntimeError("network")
    plan, mode = make_plan("исправь телефоны", True, Boom())
    assert plan == ["fix_phones"] and mode == "basic_fallback"


def test_detect_columns_by_header_and_content():
    df = pd.DataFrame({"ФИО": ["a"], "Телефон": ["87011234567"]})
    assert detect_columns(df) == {"name": "ФИО", "phone": "Телефон"}
    df2 = pd.DataFrame({"x": ["a"], "y": ["87011234567"]})
    assert detect_columns(df2) == {"name": None, "phone": "y"}
