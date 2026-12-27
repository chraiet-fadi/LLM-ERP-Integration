"""Formatting helpers shared by the UI, reports and the offline assistant."""
from __future__ import annotations

from datetime import date, datetime
from typing import Any


def money(value: Any, decimals: int = 0) -> str:
    """Format a number as US dollars, e.g. ``$1,234,567``."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if abs(number) >= 1_000_000_000:
        return f"${number / 1_000_000_000:,.{max(decimals, 1)}f}B"
    if abs(number) >= 100_000_000:
        return f"${number / 1_000_000:,.1f}M"
    return f"${number:,.{decimals}f}"


def money_exact(value: Any) -> str:
    try:
        return f"${float(value):,.2f}"
    except (TypeError, ValueError):
        return "n/a"


def compact_money(value: Any) -> str:
    """Short form used inside KPI cards (e.g. ``$48.2M``)."""
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "n/a"
    if abs(number) >= 1_000_000_000:
        return f"${number / 1_000_000_000:,.2f}B"
    if abs(number) >= 1_000_000:
        return f"${number / 1_000_000:,.2f}M"
    if abs(number) >= 1_000:
        return f"${number / 1_000:,.1f}K"
    return f"${number:,.0f}"


def number(value: Any) -> str:
    try:
        return f"{float(value):,.0f}"
    except (TypeError, ValueError):
        return "n/a"


def pct(value: Any, decimals: int = 1, signed: bool = False) -> str:
    try:
        number_value = float(value)
    except (TypeError, ValueError):
        return "n/a"
    sign = "+" if signed and number_value > 0 else ""
    return f"{sign}{number_value:,.{decimals}f}%"


def describe_period(start: Any = None, end: Any = None) -> str:
    def _fmt(value: Any) -> str | None:
        if value is None:
            return None
        if isinstance(value, (datetime, date)):
            return value.strftime("%d %b %Y")
        return str(value)

    start_text, end_text = _fmt(start), _fmt(end)
    if start_text and end_text:
        return f"{start_text} to {end_text}"
    if start_text:
        return f"from {start_text}"
    if end_text:
        return f"up to {end_text}"
    return "the full available period"


def to_native(value: Any) -> Any:
    """Convert numpy/pandas scalars to JSON-serialisable Python types."""
    if value is None:
        return None
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            return value.item()
        except Exception:
            pass
    if isinstance(value, float):
        if value != value:  # NaN
            return None
        return value
    return value
