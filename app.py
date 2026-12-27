"""NexusERP Intelligence - LLM-powered ERP Business Intelligence platform.

Run with:
    streamlit run app.py
"""
from __future__ import annotations

import importlib
import logging
from pathlib import Path

import streamlit as st

st.set_page_config(
    page_title="NexusERP Intelligence",
    page_icon=str(Path(__file__).resolve().parent / "assets" / "favicon.svg"),
    layout="wide",
    initial_sidebar_state="expanded",
)

from config.settings import settings  # noqa: E402
from dashboard import components as ui  # noqa: E402
from database.connection import get_engine  # noqa: E402
from database.security import authenticate, can_access  # noqa: E402
from database.seed import ensure_database  # noqa: E402
from src.llm_assistant import ERPAssistant  # noqa: E402
from src.logging_config import configure_logging  # noqa: E402

configure_logging()
logger = logging.getLogger(__name__)

ALL_PAGES = [
    "Executive Dashboard",
    "AI Business Assistant",
    "Sales Management",
    "Inventory Management",
    "Financial Management",
    "Human Resources",
    "Procurement Management",
    "Reports & Exports",
    "Data Management",
]

PAGE_MODULES = {
    "Executive Dashboard": "dashboard.overview",
    "AI Business Assistant": "dashboard.assistant",
    "Sales Management": "dashboard.sales",
    "Inventory Management": "dashboard.inventory",
    "Financial Management": "dashboard.finance",
    "Human Resources": "dashboard.human_resources",
    "Procurement Management": "dashboard.procurement",
    "Reports & Exports": "dashboard.reports",
    "Data Management": "dashboard.data_management",
}


@st.cache_resource(show_spinner=False)
def _bootstrap(db_url: str) -> dict:
    """Create the schema and seed the synthetic dataset on first launch."""
    engine = get_engine(db_url)
    return ensure_database(engine)


def _bootstrap_workspace() -> dict:
    try:
        with st.spinner("Preparing the ERP workspace..."):
            return _bootstrap(settings.database_url)
    except Exception as exc:  # pragma: no cover - defensive
        logger.exception("Database bootstrap failed")
        st.error("The ERP database could not be initialised. Check DATABASE_URL and file permissions, then reload the page.")
        with st.expander("Technical details"):
            st.code(f"{type(exc).__name__}: {exc}")
        st.stop()
        return {}


def _login_page() -> None:
    left, right = st.columns([1.12, 1], gap="large")
    with left:
        st.markdown(ui.login_hero_html(), unsafe_allow_html=True)
    with right:
        st.write("")
        with st.container(border=True):
            st.markdown(
                '<div class="login-title">Sign in to your workspace</div>'
                '<div class="login-sub">Use a demo account to explore the ERP intelligence platform.</div>',
                unsafe_allow_html=True,
            )
            with st.form("login_form", border=False):
                username = st.text_input("Username", placeholder="admin", key="login_username")
                password = st.text_input("Password", type="password", placeholder="Your password", key="login_password")
                submitted = st.form_submit_button("Sign in", type="primary", width="stretch")
            if submitted:
                user = authenticate(username, password)
                if user:
                    st.session_state["user"] = user
                    st.session_state["authenticated"] = True
                    st.session_state.pop("nav", None)
                    st.rerun()
                else:
                    st.error("Invalid username or password. Please try again.")
            st.markdown(
                '<div class="demo-creds"><b>Demo accounts</b><br/>'
                "<code>admin</code> / <code>admin123</code> - full access including data management<br/>"
                "<code>manager</code> / <code>manager123</code> - dashboards, assistant and reports<br/>"
                "<code>analyst</code> / <code>analyst123</code> - dashboards and assistant only</div>",
                unsafe_allow_html=True,
            )
        st.caption("Sessions are held in memory for this browser tab. Passwords are stored as salted PBKDF2 hashes in the local database.")


def _apply_deep_link(user: dict) -> None:
    """Apply a one-time ?page=... deep link for shareable bookmarks and screenshots."""
    if st.session_state.get("_deep_link_applied"):
        return
    st.session_state["_deep_link_applied"] = True
    requested = st.query_params.get("page")
    if requested and requested in ALL_PAGES and can_access(user["role"], requested):
        st.session_state["nav"] = requested


def _render_sidebar(user: dict, boot: dict) -> None:
    with st.sidebar:
        st.markdown(ui.sidebar_brand_html(), unsafe_allow_html=True)
        st.markdown('<div class="side-label" style="margin-top:0.2rem">Navigation</div>', unsafe_allow_html=True)
        pages = [page for page in ALL_PAGES if can_access(user["role"], page)]
        if st.session_state.get("nav") not in pages:
            st.session_state["nav"] = "Executive Dashboard"
        st.radio("Navigation", pages, key="nav", label_visibility="collapsed")

        assistant_status = ERPAssistant().status()
        total_records = boot.get("total_records")
        if total_records is None:
            counts = boot.get("counts") or {}
            total_records = sum(counts.values()) if isinstance(counts, dict) else 0
        db_kind = "SQLite" if settings.database_url.startswith("sqlite") else "Database"
        db_label = f"{db_kind} · {int(total_records):,} records"
        st.markdown(ui.sidebar_user_html(user, assistant_status, db_label), unsafe_allow_html=True)
        st.write("")
        if st.button("Sign out", key="logout_button", width="stretch"):
            for key in (
                "user", "authenticated", "nav", "chat_messages", "report_pdf", "report_filename",
                "report_meta", "pending_question", "dm_last_import", "dm_seed_summary",
                "_deep_link_applied", "_auto_asked",
            ):
                st.session_state.pop(key, None)
            st.rerun()
        st.markdown(
            '<div style="font-size:0.64rem;color:#64748B;text-align:center;margin-top:0.8rem;line-height:1.5">'
            "NexusERP Intelligence v1.0<br/>Academic demonstration · synthetic data</div>",
            unsafe_allow_html=True,
        )


def main() -> None:
    ui.inject_css()
    boot = _bootstrap_workspace()

    if settings.auth_enabled:
        if not st.session_state.get("authenticated"):
            _login_page()
            return
    else:
        if not st.session_state.get("authenticated"):
            st.session_state["user"] = {
                "id": 0, "username": "demo", "full_name": "Demo User",
                "role": "admin", "role_label": "Administrator",
            }
            st.session_state["authenticated"] = True

    user = st.session_state["user"]
    _apply_deep_link(user)
    _render_sidebar(user, boot)

    page = st.session_state.get("nav", "Executive Dashboard")
    if not can_access(user["role"], page):
        page = "Executive Dashboard"
        st.session_state["nav"] = page
    st.session_state["active_page"] = page

    module = importlib.import_module(PAGE_MODULES[page])
    try:
        module.render()
    except Exception as exc:  # pragma: no cover - defensive error boundary
        logger.exception("Page %s failed to render", page)
        st.error("This page could not be rendered because of an unexpected error. The details have been logged.")
        with st.expander("Technical details"):
            st.code(f"{type(exc).__name__}: {exc}")

    st.markdown(
        '<div style="text-align:center;color:#94A3B8;font-size:0.72rem;margin-top:2.2rem">'
        "NexusERP Intelligence v1.0 · Synthetic ERP dataset · AI-assisted business intelligence for academic demonstration</div>",
        unsafe_allow_html=True,
    )


main()
