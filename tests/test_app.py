"""Streamlit application smoke tests using streamlit.testing.v1.AppTest."""
from __future__ import annotations

import html
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

APP_PATH = str(Path(__file__).resolve().parent.parent / "app.py")
PAGES = [
    "Executive Dashboard", "AI Business Assistant", "Sales Management", "Inventory Management",
    "Financial Management", "Human Resources", "Procurement Management", "Reports & Exports", "Data Management",
]


def _configure_env(monkeypatch, engine, tmp_path, auth: bool) -> None:
    monkeypatch.setenv("DATABASE_URL", str(engine.url))
    monkeypatch.setenv("AUTH_ENABLED", "true" if auth else "false")
    monkeypatch.setenv("LLM_MODE", "offline")
    monkeypatch.setenv("OPENAI_API_KEY", "")
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "data"))


@pytest.fixture()
def app_env(import_engine, monkeypatch, tmp_path):
    _configure_env(monkeypatch, import_engine, tmp_path, auth=False)
    st.cache_resource.clear()
    st.cache_data.clear()
    yield import_engine


def test_all_pages_render_without_exceptions(app_env):
    at = AppTest.from_file(APP_PATH, default_timeout=150)
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]

    for page in PAGES:
        at.session_state["nav"] = page
        at.run()
        assert not at.exception, f"{page}: {[str(e.value) for e in at.exception]}"
        assert not at.error, f"{page}: {[e.value for e in at.error]}"
        markdown = "\n".join(str(element.value) for element in at.markdown)
        assert f">{html.escape(page)}<" in markdown or f">{page}<" in markdown, f"Page title missing for {page}"


def test_assistant_chat_works_in_app(app_env):
    at = AppTest.from_file(APP_PATH, default_timeout=150)
    at.run()
    at.session_state["nav"] = "AI Business Assistant"
    at.run()
    assert not at.exception
    assert len(at.chat_input) == 1

    at.chat_input[0].set_value("What are the total sales?").run()
    assert not at.exception
    assert len(at.chat_message) >= 3
    last_markdown = "\n".join(str(element.value) for element in at.chat_message[-1].markdown)
    assert "$820" in last_markdown
    assert "Demo mode" in last_markdown
    assert len(at.expander) >= 1


def test_reports_page_generates_pdf(app_env):
    at = AppTest.from_file(APP_PATH, default_timeout=180)
    at.run()
    at.session_state["nav"] = "Reports & Exports"
    at.run()
    assert not at.exception
    button = next(button for button in at.button if button.label == "Generate PDF report")
    button.click()
    at.run()
    assert not at.exception, [str(e.value) for e in at.exception]
    assert any("Report ready" in message.value for message in at.success)
    assert any(button.label == "Download PDF report" for button in at.button) or len(at.get("download_button")) >= 1


def test_deep_link_opens_requested_page(app_env):
    at = AppTest.from_file(APP_PATH, default_timeout=150)
    at.query_params["page"] = "Sales Management"
    at.run()
    assert not at.exception
    assert at.session_state["nav"] == "Sales Management"


def test_login_flow_and_role_based_navigation(import_engine, monkeypatch, tmp_path):
    _configure_env(monkeypatch, import_engine, tmp_path, auth=True)
    st.cache_resource.clear()
    st.cache_data.clear()

    at = AppTest.from_file(APP_PATH, default_timeout=150)
    at.run()
    assert not at.exception
    markdown = "\n".join(str(element.value) for element in at.markdown)
    assert "Sign in to your workspace" in markdown
    assert at.session_state.get("authenticated") is None

    at.text_input[0].set_value("admin")
    at.text_input[1].set_value("wrong-password")
    at.button[0].click()
    at.run()
    assert not at.session_state.get("authenticated")
    assert any("Invalid username or password" in element.value for element in at.error)

    at.text_input[0].set_value("admin")
    at.text_input[1].set_value("admin123")
    at.button[0].click()
    at.run()
    assert not at.exception
    assert at.session_state["authenticated"] is True
    assert at.session_state["user"]["role"] == "admin"
    admin_options = at.sidebar.radio[0].options
    assert "Data Management" in admin_options
    assert "Reports & Exports" in admin_options
    assert len(admin_options) == 9

    at2 = AppTest.from_file(APP_PATH, default_timeout=150)
    at2.run()
    at2.text_input[0].set_value("analyst")
    at2.text_input[1].set_value("analyst123")
    at2.button[0].click()
    at2.run()
    assert not at2.exception
    assert at2.session_state["user"]["role"] == "analyst"
    analyst_options = at2.sidebar.radio[0].options
    assert "AI Business Assistant" in analyst_options
    assert "Sales Management" in analyst_options
    assert "Reports & Exports" not in analyst_options
    assert "Data Management" not in analyst_options
    assert len(analyst_options) == 7
