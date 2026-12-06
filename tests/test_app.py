"""Smoke test: the dashboard renders on the committed data."""

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).parents[1] / "streamlit_app.py"


def test_dashboard_renders():
    at = AppTest.from_file(str(APP), default_timeout=120).run()
    assert not at.exception, at.exception
    assert len(at.tabs) == 7
    assert float(at.metric[0].value.replace(",", ".")) > 100  # total passages, in millions
    for i in range(len(at.radio)):
        for option in at.radio[i].options:
            at.radio[i].set_value(option).run()
            assert not at.exception, (option, at.exception)
