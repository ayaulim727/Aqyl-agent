from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "app.py")


def _click(at, label):
    next(b for b in at.button if b.label == label).click().run()


def test_full_flow_ru():
    at = AppTest.from_file(APP, default_timeout=30).run()
    _click(at, "Или взять пример: грязный список учеников")
    at.text_input[0].set_value("найди дубликаты, исправь телефоны и ФИО").run()
    _click(at, "Составить план")
    _click(at, "Применить")
    assert not at.exception
    assert any("Всё сходится" in s.value for s in at.success)


def test_empty_request_shows_error():
    at = AppTest.from_file(APP, default_timeout=30).run()
    _click(at, "Или взять пример: грязный список учеников")
    _click(at, "Составить план")
    assert any("Напишите" in e.value for e in at.error)


def test_full_flow_kazakh_has_no_russian_check_text():
    at = AppTest.from_file(APP, default_timeout=30).run()
    at.sidebar.radio[0].set_value("kk").run()
    _click(at, "Немесе мысал алу: оқушылардың «лас» тізімі")
    at.text_input[0].set_value("қайталанатын жолдарды тап, телефондарды түзет").run()
    _click(at, "Жоспар құру")
    _click(at, "Қолдану")
    assert not at.exception
    text = " ".join(m.value for m in at.markdown)
    assert "Бәрі сәйкес" in " ".join(s.value for s in at.success)
    assert "Число строк" not in text
    assert "Жол саны: болды 315" in text
