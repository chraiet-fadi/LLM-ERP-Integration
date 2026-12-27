"""Reusable UI building blocks for the Streamlit dashboard."""
from __future__ import annotations

import calendar
import html
from datetime import date, timedelta
from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from dashboard.styles import CSS, icon
from src.formatting import compact_money, money, number, pct

PERIOD_PRESETS = ["All time", "Last 12 months", "Last 6 months", "Last 90 days", "This year", "Last year", "Custom"]


# ---------------------------------------------------------------------------
# Layout & style helpers
# ---------------------------------------------------------------------------
def inject_css() -> None:
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def _esc(value: Any) -> str:
    return html.escape(str(value), quote=True)


def _tint(hex_color: str, alpha: float = 0.12) -> str:
    value = hex_color.lstrip("#")
    if len(value) == 3:
        value = "".join(ch * 2 for ch in value)
    try:
        r, g, b = int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)
        return f"rgba({r},{g},{b},{alpha})"
    except Exception:
        return "rgba(79,70,229,0.12)"


def page_header(eyebrow: str, title: str, subtitle: str | None = None) -> None:
    markup = f'<div class="page-eyebrow">{_esc(eyebrow)}</div><div class="page-title">{_esc(title)}</div>'
    if subtitle:
        markup += f'<div class="page-subtitle">{_esc(subtitle)}</div>'
    st.markdown(markup, unsafe_allow_html=True)


def section(title: str, subtitle: str | None = None) -> None:
    markup = f'<div class="section-head"><div><div class="section-title">{_esc(title)}</div>'
    if subtitle:
        markup += f'<div class="section-sub">{_esc(subtitle)}</div>'
    markup += "</div></div>"
    st.markdown(markup, unsafe_allow_html=True)


def pill(text: str, tone: str = "info") -> str:
    return f'<span class="pill pill-{tone}">{_esc(text)}</span>'


def empty_state(message: str, hint: str | None = None) -> None:
    markup = f'<div class="empty-state"><div class="empty-title">{_esc(message)}</div>'
    if hint:
        markup += f'<div class="empty-hint">{_esc(hint)}</div>'
    markup += "</div>"
    st.markdown(markup, unsafe_allow_html=True)


def insight(title: str, body_html: str, tone: str = "info", icon_name: str = "spark") -> None:
    st.markdown(
        f'<div class="insight {tone}"><div class="insight-title">{icon(icon_name, 15)} {_esc(title)}</div>'
        f'<div class="insight-body">{body_html}</div></div>',
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# KPI cards
# ---------------------------------------------------------------------------
def _kpi_html(card: dict[str, Any]) -> str:
    accent = card.get("accent", "#4F46E5")
    icon_bg = card.get("icon_bg") or _tint(accent, 0.12)
    tone = card.get("delta_tone", "flat")
    arrow = {"up": "&#9650;", "down": "&#9660;"}.get(tone, "")
    delta_html = ""
    if card.get("delta"):
        delta_html = f'<div class="kpi-delta {tone}">{arrow} {_esc(card["delta"])}</div>'
    note_html = f'<div class="kpi-note">{_esc(card["note"])}</div>' if card.get("note") else ""
    return (
        f'<div class="kpi-card" style="--accent:{accent};--icon-bg:{icon_bg}">'
        f'<div class="kpi-top"><div class="kpi-label">{_esc(card["label"])}</div>'
        f'<div class="kpi-icon">{icon(card.get("icon", "chart"), 16)}</div></div>'
        f'<div class="kpi-value">{_esc(card["value"])}</div>{delta_html}{note_html}</div>'
    )


def kpi_grid(cards: list[dict[str, Any]], columns: int = 4) -> None:
    for row_idx, start in enumerate(range(0, len(cards), columns)):
        if row_idx > 0:
            st.markdown('<div class="kpi-row-gap"></div>', unsafe_allow_html=True)
        cols = st.columns(columns, gap="medium")
        for col, card in zip(cols, cards[start:start + columns]):
            with col:
                st.markdown(_kpi_html(card), unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Charts & tables
# ---------------------------------------------------------------------------
def chart_card(title: str, fig: go.Figure, subtitle: str | None = None, key: str | None = None) -> None:
    with st.container(border=True):
        markup = f'<div class="section-title-sm">{_esc(title)}</div>'
        if subtitle:
            markup += f'<div class="section-sub-sm">{_esc(subtitle)}</div>'
        st.markdown(markup, unsafe_allow_html=True)
        kwargs: dict[str, Any] = {"width": "stretch", "theme": None, "config": {"displayModeBar": False, "responsive": True}}
        if key:
            kwargs["key"] = key
        st.plotly_chart(fig, **kwargs)


def data_table(df: pd.DataFrame | None, column_config: dict[str, Any] | None = None, height: int | None = None,
               key: str | None = None, empty_message: str = "No records to display") -> None:
    if df is None or df.empty:
        empty_state(empty_message, "Adjust the filters or date range to see results.")
        return
    kwargs: dict[str, Any] = {"width": "stretch", "hide_index": True}
    if column_config:
        kwargs["column_config"] = column_config
    if height:
        kwargs["height"] = height
    if key:
        kwargs["key"] = key
    st.dataframe(df, **kwargs)


def alert_list(alerts: list[dict[str, Any]], limit: int | None = None) -> None:
    if not alerts:
        insight("No active alerts", "All monitored indicators are within their configured thresholds.", tone="success", icon_name="check")
        return
    items = alerts[:limit] if limit else alerts
    parts: list[str] = []
    for alert in items:
        severity = str(alert.get("severity", "Low"))
        parts.append(
            f'<div class="alert-row"><div class="alert-dot {_esc(severity)}"></div><div>'
            f'<div class="alert-head"><span class="alert-title">{_esc(alert.get("title", ""))}</span>'
            f'<span class="alert-module">{_esc(alert.get("module", ""))}</span>'
            f'{pill(severity, severity.lower())}</div>'
            f'<div class="alert-msg">{_esc(alert.get("message", ""))}</div></div></div>'
        )
    st.markdown("".join(parts), unsafe_allow_html=True)


def rec_card(rec: dict[str, Any], index: int | None = None) -> None:
    severity = str(rec.get("severity", "Low"))
    prefix = f"{index}. " if index is not None else ""
    st.markdown(
        f'<div class="rec-card"><div class="rec-head">{pill(severity, severity.lower())}'
        f'{pill(rec.get("module", ""), "neutral")}'
        f'<span class="rec-title">{_esc(prefix)}{_esc(rec.get("title", ""))}</span></div>'
        f'<div class="rec-line"><b>Issue:</b> {_esc(rec.get("issue", ""))}</div>'
        f'<div class="rec-line"><b>Supporting data:</b> {_esc(rec.get("evidence", ""))}</div>'
        f'<div class="rec-line"><b>Business impact:</b> {_esc(rec.get("impact", ""))}</div>'
        f'<div class="rec-line"><b>Suggested action:</b> {_esc(rec.get("action", ""))}</div></div>',
        unsafe_allow_html=True,
    )


def chart_from_spec(spec: dict[str, Any] | None, key: str | None = None) -> None:
    """Render a tool chart specification produced by the analytics toolkit."""
    if not spec:
        return
    from src.eda import CHART_COLORS, INDIGO, SKY, _hbar_left_margin, _layout

    kind = spec.get("type")
    if kind == "line":
        fig = go.Figure(go.Scatter(
            x=spec.get("x", []), y=spec.get("y", []), mode="lines+markers", name=spec.get("name", "Value"),
            line=dict(color=INDIGO, width=3), marker=dict(size=5, color=INDIGO),
            fill="tozeroy", fillcolor="rgba(79,70,229,0.08)",
        ))
        _layout(fig, None, height=310, legend=False, margin=dict(l=64, r=20, t=20, b=46))
        fig.update_xaxes(type="category", nticks=12, automargin=True)
        fig.update_yaxes(tickprefix="$", tickformat=",.0f", automargin=True)
    elif kind == "bar":
        orientation = spec.get("orientation", "v")
        values = spec.get("x", [])
        labels = spec.get("y", [])
        if orientation == "h":
            x_lbl = (spec.get("x_label") or "").lower()
            is_money = any(tok in x_lbl for tok in ("usd", "value", "revenue", "salary", "spend", "profit"))
            text = [compact_money(v) if is_money else f"{float(v):,.0f}" for v in values]
            fig = go.Figure(go.Bar(
                x=values, y=labels, orientation="h", text=text, textposition="outside", cliponaxis=False,
                marker_color=INDIGO, hovertemplate="<b>%{y}</b><br>%{x:,.2f}<extra></extra>",
            ))
            left_m = _hbar_left_margin(labels, minimum=125, maximum=210)
            _layout(fig, None, height=max(260, 30 * len(labels) + 56), legend=False, margin=dict(l=left_m, r=68, t=18, b=14))
            max_val = max((float(v) for v in values), default=1.0)
            fig.update_xaxes(visible=False, range=[0, max_val * 1.25])
            fig.update_yaxes(automargin=True)
        else:
            fig = go.Figure(go.Bar(
                x=labels, y=values, text=[f"{float(v):,.0f}" for v in values], textposition="outside", cliponaxis=False,
                marker_color=SKY, hovertemplate="<b>%{x}</b><br>%{y:,.2f}<extra></extra>",
            ))
            _layout(fig, None, height=300, legend=False, margin=dict(l=20, r=20, t=28, b=42))
            fig.update_yaxes(visible=False)
            fig.update_xaxes(automargin=True)
    elif kind == "pie":
        fig = go.Figure(go.Pie(
            labels=spec.get("labels", []), values=spec.get("values", []), hole=0.60,
            marker=dict(colors=CHART_COLORS, line=dict(color="white", width=2)),
            textinfo="percent", hovertemplate="<b>%{label}</b><br>$%{value:,.0f} (%{percent})<extra></extra>",
        ))
        _layout(fig, None, height=300, legend=True, margin=dict(l=12, r=12, t=16, b=16))
        fig.update_layout(legend=dict(orientation="h", yanchor="top", y=-0.04, xanchor="center", x=0.5, font=dict(size=11)))
    else:
        return
    kwargs: dict[str, Any] = {"width": "stretch", "theme": None, "config": {"displayModeBar": False, "responsive": True}}
    if key:
        kwargs["key"] = key
    st.plotly_chart(fig, **kwargs)


# ---------------------------------------------------------------------------
# Date range selector
# ---------------------------------------------------------------------------
def _shift_months(value: date, months: int) -> date:
    total = value.year * 12 + (value.month - 1) + months
    year, month = divmod(total, 12)
    month += 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _preset_range(preset: str, min_date: date, max_date: date) -> tuple[date, date]:
    if preset == "All time":
        return min_date, max_date
    if preset == "Last 12 months":
        start = _shift_months(max_date, -12) + timedelta(days=1)
    elif preset == "Last 6 months":
        start = _shift_months(max_date, -6) + timedelta(days=1)
    elif preset == "Last 90 days":
        start = max_date - timedelta(days=89)
    elif preset == "This year":
        start = date(max_date.year, 1, 1)
    elif preset == "Last year":
        start = date(max_date.year - 1, 1, 1)
        return max(min_date, start), min(max_date, date(max_date.year - 1, 12, 31))
    else:
        start = min_date
    return max(min_date, start), max_date


def date_range_selector(key_prefix: str, min_date: date, max_date: date, default: str = "All time") -> tuple[date, date, str]:
    """Render the period selector and return the inclusive (start, end, label)."""
    default_index = PERIOD_PRESETS.index(default) if default in PERIOD_PRESETS else 0
    cols = st.columns([1.15, 1.0, 1.0, 2.3], vertical_alignment="bottom")
    with cols[0]:
        preset = st.selectbox("Period", PERIOD_PRESETS, index=default_index, key=f"{key_prefix}_period")
    if preset == "Custom":
        with cols[1]:
            start = st.date_input("From", value=min_date, min_value=min_date, max_value=max_date, key=f"{key_prefix}_custom_from")
        with cols[2]:
            end = st.date_input("To", value=max_date, min_value=min_date, max_value=max_date, key=f"{key_prefix}_custom_to")
    else:
        start, end = _preset_range(preset, min_date, max_date)
        suffix = preset.replace(" ", "_").replace("-", "_")
        with cols[1]:
            st.date_input("From", value=start, min_value=min_date, max_value=max_date, disabled=True, key=f"{key_prefix}_from_{suffix}")
        with cols[2]:
            st.date_input("To", value=end, min_value=min_date, max_value=max_date, disabled=True, key=f"{key_prefix}_to_{suffix}")
    if start > end:
        start, end = end, start
    days = (end - start).days + 1
    with cols[3]:
        st.markdown(
            f'<div class="period-chip">'
            f'<div class="period-chip-label">Active period</div>'
            f'<div class="period-chip-value">{start.strftime("%d %b %Y")} &rarr; {end.strftime("%d %b %Y")}</div>'
            f'<div class="period-chip-sub">{days:,} days · relative presets anchor to the latest data date</div></div>',
            unsafe_allow_html=True,
        )
    st.markdown('<div style="height:0.55rem"></div>', unsafe_allow_html=True)
    return start, end, f"{start.strftime('%d %b %Y')} to {end.strftime('%d %b %Y')}"


# ---------------------------------------------------------------------------
# Branding / login / sidebar HTML
# ---------------------------------------------------------------------------
def login_hero_html() -> str:
    features = [
        ("spark", "Natural-language analytics", "Ask about sales, stock, profit, people and suppliers in plain English."),
        ("shield", "Verified numbers only", "Every figure is computed by validated analytics tools over the ERP database."),
        ("bolt", "Actionable recommendations", "Rule-based insights with evidence, business impact and suggested next steps."),
    ]
    feature_html = "".join(
        f'<div class="login-feature"><div class="login-feature-icon">{icon(name, 16)}</div>'
        f'<div><div class="login-feature-title">{_esc(title)}</div><div class="login-feature-text">{_esc(text)}</div></div></div>'
        for name, title, text in features
    )
    stats_html = (
        '<div class="login-stats">'
        '<div><div class="login-stat-val">125K+</div><div class="login-stat-lbl">ERP records</div></div>'
        '<div><div class="login-stat-val">5</div><div class="login-stat-lbl">Core modules</div></div>'
        '<div><div class="login-stat-val">100%</div><div class="login-stat-lbl">Verified SQL/KPIs</div></div>'
        '</div>'
    )
    return (
        '<div class="login-hero"><div>'
        f'<div class="login-brand"><div class="login-brand-mark">{icon("chart", 19)}</div>'
        '<div><div class="login-brand-name">NexusERP Intelligence</div>'
        '<div style="font-size:0.63rem;letter-spacing:0.15em;text-transform:uppercase;color:#818CF8;font-weight:700">AI Business Intelligence Platform</div></div></div>'
        '<h1>Enterprise intelligence,<br/>powered by your data.</h1>'
        '<p>Unify sales, inventory, finance, HR and procurement in one workspace and ask questions in natural language. '
        'The AI assistant retrieves verified figures from the ERP database and turns them into clear, defensible answers.</p>'
        f'{feature_html}</div>'
        f'<div>{stats_html}'
        '<div style="font-size:0.71rem;color:#818CF8;letter-spacing:0.04em;margin-top:0.85rem">Five ERP modules &nbsp;·&nbsp; AI business assistant &nbsp;·&nbsp; PDF &amp; CSV reporting</div></div>'
        '</div>'
    )


def sidebar_brand_html() -> str:
    return (
        f'<div class="side-brand"><div class="side-brand-mark">{icon("chart", 19)}</div>'
        '<div><div class="side-brand-name">NexusERP</div>'
        '<div class="side-brand-sub">Intelligence</div></div></div>'
    )


def sidebar_user_html(user: dict[str, Any], status: dict[str, Any], db_label: str) -> str:
    name = user.get("full_name") or user.get("username", "User")
    initials = "".join(part[0] for part in str(name).split()[:2]).upper() or "U"
    dot_class = "" if status.get("llm_available") else "off"
    return (
        '<div class="side-divider"></div>'
        '<div class="side-label" style="margin-top:0">Workspace</div>'
        f'<div class="side-user"><div class="side-avatar">{_esc(initials)}</div>'
        f'<div><div class="side-user-name">{_esc(name)}</div>'
        f'<div class="side-user-role">{_esc(user.get("role_label", user.get("role", "")))} · @{_esc(user.get("username", ""))}</div></div></div>'
        f'<div class="side-status"><span class="side-dot {dot_class}"></span><span><b>{_esc(status.get("label", ""))}</b></span></div>'
        f'<div class="side-status"><span class="side-dot"></span><span>{_esc(db_label)}</span></div>'
    )


# ---------------------------------------------------------------------------
# Table preparation helper
# ---------------------------------------------------------------------------
def prepare_table(
    df: pd.DataFrame,
    columns: list[str] | None = None,
    rename: dict[str, str] | None = None,
    money_cols: list[str] | None = None,
    pct_cols: list[str] | None = None,
    int_cols: list[str] | None = None,
    date_cols: list[str] | None = None,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Select/rename columns and build a Streamlit column_config for consistent formatting."""
    work = df.copy() if df is not None else pd.DataFrame()
    if columns is not None:
        work = work[[column for column in columns if column in work.columns]]
    if rename:
        work = work.rename(columns={key: value for key, value in rename.items() if key in work.columns})
    config: dict[str, Any] = {}
    for column in (money_cols or []):
        if column in work.columns:
            config[column] = st.column_config.NumberColumn(column, format="dollar")
    for column in (pct_cols or []):
        if column in work.columns:
            config[column] = st.column_config.NumberColumn(column, format="%.1f%%")
    for column in (int_cols or []):
        if column in work.columns:
            config[column] = st.column_config.NumberColumn(column, format="%.0f")
    for column in (date_cols or []):
        if column in work.columns:
            config[column] = st.column_config.DateColumn(column, format="YYYY-MM-DD")
    return work.reset_index(drop=True), config
