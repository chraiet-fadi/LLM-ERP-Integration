"""Cached data access helpers for the Streamlit dashboard."""
from __future__ import annotations

from datetime import date
from typing import Any

import streamlit as st

from config.settings import settings
from database.connection import get_engine
from database.queries import get_data_bounds
from src.business_intelligence import BusinessIntelligence


@st.cache_resource(show_spinner=False, max_entries=32)
def _bi_cached(db_url: str, start_iso: str | None, end_iso: str | None) -> BusinessIntelligence:
    engine = get_engine(db_url)
    start = date.fromisoformat(start_iso) if start_iso else None
    end = date.fromisoformat(end_iso) if end_iso else None
    return BusinessIntelligence(engine, start=start, end=end)


def get_bi(start: date | None = None, end: date | None = None) -> BusinessIntelligence:
    """Return a cached BusinessIntelligence instance for the current database and period."""
    return _bi_cached(
        settings.database_url,
        start.isoformat() if start else None,
        end.isoformat() if end else None,
    )


def get_bounds() -> tuple[date | None, date | None]:
    return get_data_bounds(get_engine())


def clear_data_caches() -> None:
    """Invalidate cached analytics after data imports or database regeneration."""
    _bi_cached.clear()
    st.cache_data.clear()
