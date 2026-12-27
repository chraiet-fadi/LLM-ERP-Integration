"""Exploratory Data Analysis: statistical summaries and charts.

Interactive Plotly figures are used by the Streamlit dashboard; Matplotlib and
Seaborn produce static PNG charts for PDF reports and the notebook. All charts
are built from real database records loaded through ``BusinessIntelligence``.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import seaborn as sns
from plotly.subplots import make_subplots

from src import analytics as an
from src.business_intelligence import BusinessIntelligence
from src.formatting import compact_money

INDIGO = "#0F4C5C"   # Primary editorial teal-slate accent
SKY = "#4A7C88"      # Secondary muted teal
EMERALD = "#1E6F4E"  # Editorial positive green
AMBER = "#C07A20"    # Editorial ochre warning
ROSE = "#AE3236"     # Editorial brick critical
VIOLET = "#355C69"   # Deep slate-teal
SLATE = "#7A7870"    # Warm neutral gray
TEAL = "#2B6E7E"     # Mid teal
BAR_MUTED = "#C8CCD0"
BAR_LEADER = "#0F4C5C"
CHART_COLORS = ["#0F4C5C", "#2B6E7E", "#5A93A0", "#95B3BA", "#C9CDD0", "#8D8B83", "#3B5962", "#B5B2A8"]
STATUS_COLORS = {"Healthy": EMERALD, "Low Stock": AMBER, "Out of Stock": ROSE}
PAYMENT_COLORS = {"Paid": EMERALD, "Partially Paid": AMBER, "Unpaid": "#64858E", "Overdue": ROSE}
FONT_FAMILY = "IBM Plex Sans, -apple-system, BlinkMacSystemFont, Segoe UI, sans-serif"


def _rank_colors(count: int, highlight_top: int = 1) -> list[str]:
    """Return muted bar colors with only the top-ranked bar(s) accented."""
    if count <= 0:
        return []
    colors = [BAR_MUTED] * count
    for idx in range(max(0, count - highlight_top), count):
        colors[idx] = BAR_LEADER
    return colors


def _hbar_left_margin(labels: Any, minimum: int = 115, maximum: int = 215) -> int:
    try:
        max_len = max((len(str(label)) for label in labels if label is not None), default=10)
    except Exception:
        max_len = 12
    return int(max(minimum, min(maximum, max_len * 7.2 + 22)))


def _money_tick_vals(series_list: list[Any], n_ticks: int = 5) -> tuple[list[float], list[str]] | None:
    """Compute clean compact currency tick positions and labels (e.g. $0, $400K, $1.2M)."""
    values: list[float] = []
    for series in series_list:
        if series is None:
            continue
        arr = pd.to_numeric(pd.Series(series), errors="coerce").dropna()
        if not arr.empty:
            values.extend([float(arr.min()), float(arr.max())])
    if not values:
        return None
    low = min(0.0, min(values))
    high = max(values)
    if high <= low:
        return None
    span = high - low
    raw_step = span / max(1, n_ticks - 1)
    magnitude = 10 ** np.floor(np.log10(raw_step))
    residual = raw_step / magnitude
    if residual <= 1.0:
        nice_step = 1.0 * magnitude
    elif residual <= 2.0:
        nice_step = 2.0 * magnitude
    elif residual <= 2.5:
        nice_step = 2.5 * magnitude
    elif residual <= 5.0:
        nice_step = 5.0 * magnitude
    else:
        nice_step = 10.0 * magnitude
    start = np.floor(low / nice_step) * nice_step
    end = np.ceil(high / nice_step) * nice_step
    ticks = np.arange(start, end + nice_step * 0.5, nice_step).tolist()
    labels = []
    for v in ticks:
        if abs(v) < 1e-6:
            labels.append("$0")
        elif abs(v) >= 1_000_000:
            labels.append(f"-${abs(v) / 1_000_000:.1f}M" if v < 0 else f"${v / 1_000_000:.1f}M")
        elif abs(v) >= 1_000:
            labels.append(f"-${abs(v) / 1_000:.0f}K" if v < 0 else f"${v / 1_000:.0f}K")
        else:
            labels.append(f"-${abs(v):.0f}" if v < 0 else f"${v:.0f}")
    return ticks, labels


def _layout(
    fig: go.Figure,
    title: str | None = None,
    height: int = 350,
    legend: bool = True,
    margin: dict[str, int] | None = None,
) -> go.Figure:
    default_margin = dict(l=54, r=20, t=52 if title else 28, b=42)
    layout: dict[str, Any] = dict(
        height=height,
        margin=margin if margin is not None else default_margin,
        font=dict(family=FONT_FAMILY, size=11.5, color="#52514C"),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        hoverlabel=dict(bgcolor="#141413", font_size=11.5, font_family=FONT_FAMILY, font_color="#F8F7F4", bordercolor="#141413"),
        showlegend=legend,
        barcornerradius=2,
    )
    if title:
        layout["title"] = dict(text=title, x=0, xanchor="left", font=dict(size=14, color="#141413", family=FONT_FAMILY))
    fig.update_layout(**layout)
    if legend:
        fig.update_layout(legend=dict(
            orientation="h", yanchor="bottom", y=1.03, xanchor="right", x=1,
            title=None, font=dict(size=11, color="#52514C"), bgcolor="rgba(0,0,0,0)",
        ))
    fig.update_xaxes(
        showgrid=False, linecolor="#DDDAD2", linewidth=1,
        tickfont=dict(size=10.5, color="#7A7870"), automargin=True,
    )
    fig.update_yaxes(
        gridcolor="#ECEAE3", gridwidth=1, zeroline=False, linecolor="rgba(0,0,0,0)",
        tickfont=dict(size=10.5, color="#7A7870"), automargin=True,
    )
    return fig


def _empty_figure(message: str = "No data available for the selected filters", height: int = 340) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=message, x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False, font=dict(size=13, color="#94A3B8", family=FONT_FAMILY))
    fig.update_xaxes(visible=False)
    fig.update_yaxes(visible=False)
    fig.update_layout(height=height, margin=dict(l=16, r=16, t=16, b=16), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)")
    return fig


def _donut(
    df: pd.DataFrame,
    names: str,
    values: str,
    title: str,
    colors: list[str] | dict[str, str] | None = None,
    height: int = 360,
    money: bool = True,
    center_label: str | None = "Total",
) -> go.Figure:
    if df is None or df.empty:
        return _empty_figure(height=height)
    color_arg: Any = None
    if isinstance(colors, dict):
        color_arg = names
        color_map = colors
    else:
        color_map = None
    fig = px.pie(
        df, names=names, values=values, hole=0.64,
        color=color_arg, color_discrete_map=color_map, color_discrete_sequence=None if color_map else (colors or CHART_COLORS),
    )
    value_format = "%{value:$,.0f}" if money else "%{value:,.0f}"
    fig.update_traces(
        textposition="inside", textinfo="percent", insidetextorientation="horizontal",
        hovertemplate="<b>%{label}</b><br>" + value_format + " (%{percent})<extra></extra>",
        marker=dict(line=dict(color="white", width=2.5)),
        textfont=dict(size=11, color="white", family=FONT_FAMILY),
    )
    total_val = float(pd.to_numeric(df[values], errors="coerce").fillna(0).sum())
    if center_label:
        formatted_total = compact_money(total_val) if money else f"{total_val:,.0f}"
        fig.add_annotation(
            text=f"<b>{formatted_total}</b><br><span style='font-size:10px;color:#7A7870'>{center_label}</span>",
            x=0.5, y=0.5, xref="paper", yref="paper", showarrow=False,
            font=dict(size=15.5, color="#141413", family=FONT_FAMILY), align="center",
        )
    _layout(
        fig, title, height, legend=True,
        margin=dict(l=12, r=12, t=44 if title else 16, b=16),
    )
    fig.update_layout(
        legend=dict(
            orientation="h", yanchor="top", y=-0.04, xanchor="center", x=0.5,
            title=None, font=dict(size=10.5, color="#52514C"), bgcolor="rgba(0,0,0,0)",
        )
    )
    return fig


# ---------------------------------------------------------------------------
# Plotly figures
# ---------------------------------------------------------------------------
def fig_sales_trend(monthly: pd.DataFrame, title: str = "Revenue and order volume") -> go.Figure:
    if monthly is None or monthly.empty:
        return _empty_figure(height=360)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(
        x=monthly["month_start"], y=monthly["orders"], name="Orders",
        marker_color="#DDDAD2", marker_line_width=0, opacity=0.9,
        hovertemplate="%{x|%b %Y}<br>Orders: %{y:,.0f}<extra></extra>",
    ), secondary_y=True)
    fig.add_trace(go.Scatter(
        x=monthly["month_start"], y=monthly["revenue"], name="Revenue", mode="lines+markers",
        line=dict(color=INDIGO, width=2.5),
        marker=dict(size=5, color=INDIGO, line=dict(color="white", width=1.2)),
        fill="tozeroy", fillcolor="rgba(15,76,92,0.06)",
        hovertemplate="%{x|%b %Y}<br>Revenue: $%{y:,.0f}<extra></extra>",
    ), secondary_y=False)
    _layout(fig, title, 360, margin=dict(l=64, r=58, t=52 if title else 34, b=44))
    ticks = _money_tick_vals([monthly["revenue"]])
    if ticks:
        fig.update_yaxes(tickvals=ticks[0], ticktext=ticks[1], secondary_y=False, rangemode="tozero")
    else:
        fig.update_yaxes(tickprefix="$", tickformat=",.0f", secondary_y=False)
    fig.update_yaxes(
        showgrid=False, tickformat=",.0f", title_text="Orders", title_standoff=10,
        title_font=dict(size=11, color="#64748B"), secondary_y=True, rangemode="tozero",
    )
    fig.update_xaxes(tickformat="%b %Y", dtick="M2", tickangle=0, showgrid=False)
    return fig


def fig_revenue_profit_trend(finance: pd.DataFrame, title: str = "Revenue, operating expenses and net profit") -> go.Figure:
    if finance is None or finance.empty:
        return _empty_figure(height=360)
    fig = go.Figure()
    fig.add_trace(go.Bar(
        x=finance["month_start"], y=finance["revenue"], name="Revenue", marker_color="#0F4C5C",
        hovertemplate="%{x|%b %Y}<br>Revenue: $%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Bar(
        x=finance["month_start"], y=finance["opex"], name="Operating expenses", marker_color="#D4D0C7",
        hovertemplate="%{x|%b %Y}<br>Operating expenses: $%{y:,.0f}<extra></extra>",
    ))
    fig.add_trace(go.Scatter(
        x=finance["month_start"], y=finance["net_profit"], name="Net profit", mode="lines+markers",
        line=dict(color=EMERALD, width=2.4),
        marker=dict(size=5.5, color=EMERALD, line=dict(color="white", width=1.2)),
        hovertemplate="%{x|%b %Y}<br>Net profit: $%{y:,.0f}<extra></extra>",
    ))
    _layout(fig, title, 360, margin=dict(l=64, r=20, t=52 if title else 34, b=44))
    fig.update_layout(barmode="group", bargap=0.28, bargroupgap=0.08)
    ticks = _money_tick_vals([finance["revenue"], finance["opex"], finance["net_profit"]])
    if ticks:
        fig.update_yaxes(tickvals=ticks[0], ticktext=ticks[1])
    else:
        fig.update_yaxes(tickprefix="$", tickformat=",.0f")
    fig.update_xaxes(tickformat="%b %Y", dtick="M2", tickangle=0, showgrid=False)
    return fig


def fig_revenue_by_region(region_df: pd.DataFrame, title: str = "Revenue by region") -> go.Figure:
    return _donut(region_df, "region", "revenue", title, colors=CHART_COLORS, height=360, center_label="Total revenue")


def fig_category_bar(category_df: pd.DataFrame, title: str = "Revenue by product category") -> go.Figure:
    if category_df is None or category_df.empty:
        return _empty_figure(height=350)
    data = category_df.sort_values("revenue", ascending=True).copy()
    data["label"] = data["revenue"].map(compact_money)
    left_m = _hbar_left_margin(data["category"], minimum=115, maximum=180)
    fig = go.Figure(go.Bar(
        x=data["revenue"], y=data["category"], orientation="h", text=data["label"],
        textposition="outside", cliponaxis=False, marker_color=_rank_colors(len(data), highlight_top=1),
        textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY),
        customdata=np.stack([data["units"], data["margin_pct"]], axis=-1) if {"units", "margin_pct"} <= set(data.columns) else None,
        hovertemplate="<b>%{y}</b><br>Revenue: $%{x:,.0f}<extra></extra>",
    ))
    _layout(fig, title, 350, legend=False, margin=dict(l=left_m, r=68, t=48 if title else 18, b=18))
    fig.update_xaxes(visible=False, range=[0, float(data["revenue"].max()) * 1.24])
    fig.update_yaxes(title=None, tickfont=dict(size=11, color="#52514C"), automargin=True)
    return fig


def fig_top_products(product_df: pd.DataFrame, title: str = "Top products by revenue", value_col: str = "revenue") -> go.Figure:
    if product_df is None or product_df.empty:
        return _empty_figure(height=350)
    data = product_df.sort_values(value_col, ascending=True).copy()
    if value_col == "revenue":
        data["label"] = data["revenue"].map(compact_money)
    else:
        data["label"] = data[value_col].map(lambda value: f"{value:,.0f}")
    left_m = _hbar_left_margin(data["product_name"], minimum=150, maximum=225)
    fig = go.Figure(go.Bar(
        x=data[value_col], y=data["product_name"], orientation="h", text=data["label"],
        textposition="outside", cliponaxis=False, marker_color=_rank_colors(len(data), highlight_top=1),
        textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>%{x:,.0f}<extra></extra>",
    ))
    height = max(350, 32 * len(data) + 46)
    _layout(fig, title, height, legend=False, margin=dict(l=left_m, r=68, t=48 if title else 18, b=18))
    fig.update_xaxes(visible=False, range=[0, float(data[value_col].max()) * 1.24])
    fig.update_yaxes(title=None, tickfont=dict(size=10.5, color="#52514C"), automargin=True)
    return fig


def fig_top_customers(customer_df: pd.DataFrame, title: str = "Top customers by revenue") -> go.Figure:
    if customer_df is None or customer_df.empty:
        return _empty_figure(height=360)
    data = customer_df.sort_values("revenue", ascending=True).copy()
    data["label"] = data["revenue"].map(compact_money)
    left_m = _hbar_left_margin(data["customer_name"], minimum=150, maximum=225)
    fig = go.Figure(go.Bar(
        x=data["revenue"], y=data["customer_name"], orientation="h", text=data["label"],
        textposition="outside", cliponaxis=False, marker_color=_rank_colors(len(data), highlight_top=1),
        textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>Revenue: $%{x:,.0f}<extra></extra>",
    ))
    height = max(360, 34 * len(data) + 46)
    _layout(fig, title, height, legend=False, margin=dict(l=left_m, r=68, t=48 if title else 18, b=18))
    fig.update_xaxes(visible=False, range=[0, float(data["revenue"].max()) * 1.24])
    fig.update_yaxes(title=None, tickfont=dict(size=10.5, color="#52514C"), automargin=True)
    return fig


def fig_inventory_warehouse(wh_df: pd.DataFrame, title: str = "Inventory value by warehouse") -> go.Figure:
    if wh_df is None or wh_df.empty:
        return _empty_figure(height=350)
    data = wh_df.sort_values("stock_value", ascending=True).copy()
    data["label"] = data["stock_value"].map(compact_money)
    left_m = _hbar_left_margin(data["warehouse_name"], minimum=120, maximum=180)
    fig = go.Figure(go.Bar(
        x=data["stock_value"], y=data["warehouse_name"], orientation="h", text=data["label"],
        textposition="outside", cliponaxis=False, marker_color=_rank_colors(len(data), highlight_top=1),
        textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>Stock value: $%{x:,.0f}<extra></extra>",
    ))
    _layout(fig, title, 350, legend=False, margin=dict(l=left_m, r=68, t=48 if title else 18, b=18))
    fig.update_xaxes(visible=False, range=[0, float(data["stock_value"].max()) * 1.24])
    fig.update_yaxes(title=None, tickfont=dict(size=11, color="#52514C"), automargin=True)
    return fig


def fig_inventory_status(inventory_df: pd.DataFrame, title: str = "Stock health by warehouse record") -> go.Figure:
    if inventory_df is None or inventory_df.empty:
        return _empty_figure(height=350)
    counts = inventory_df["stock_status"].value_counts().reset_index()
    counts.columns = ["stock_status", "records"]
    order = ["Healthy", "Low Stock", "Out of Stock"]
    counts["_order"] = counts["stock_status"].map({name: i for i, name in enumerate(order)})
    counts = counts.sort_values("_order")
    return _donut(counts, "stock_status", "records", title, colors=STATUS_COLORS, height=350, money=False, center_label="Records")


def fig_expense_breakdown(expense_df: pd.DataFrame, title: str = "Operating expenses by category") -> go.Figure:
    if expense_df is None or expense_df.empty:
        return _empty_figure(height=350)
    data = expense_df.head(10).sort_values("amount", ascending=True).copy()
    data["label"] = data["amount"].map(compact_money)
    left_m = _hbar_left_margin(data["category"], minimum=130, maximum=210)
    fig = go.Figure(go.Bar(
        x=data["amount"], y=data["category"], orientation="h", text=data["label"],
        textposition="outside", cliponaxis=False, marker_color=_rank_colors(len(data), highlight_top=1),
        textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>Amount: $%{x:,.0f}<extra></extra>",
    ))
    _layout(fig, title, 350, legend=False, margin=dict(l=left_m, r=68, t=48 if title else 18, b=18))
    fig.update_xaxes(visible=False, range=[0, float(data["amount"].max()) * 1.24])
    fig.update_yaxes(title=None, tickfont=dict(size=10.5, color="#52514C"), automargin=True)
    return fig


def fig_payment_status(status_df: pd.DataFrame, title: str = "Invoice status (amount)") -> go.Figure:
    if status_df is None or status_df.empty:
        return _empty_figure(height=350)
    return _donut(status_df, "status", "amount", title, colors=PAYMENT_COLORS, height=350, money=True, center_label="Invoiced")


def fig_headcount(dept_df: pd.DataFrame, title: str = "Employees by department") -> go.Figure:
    if dept_df is None or dept_df.empty:
        return _empty_figure(height=350)
    data = dept_df.sort_values("headcount", ascending=True).copy()
    data["label"] = data["headcount"].map(lambda value: f"{value:,.0f}")
    left_m = _hbar_left_margin(data["department_name"], minimum=125, maximum=190)
    fig = go.Figure(go.Bar(
        x=data["headcount"], y=data["department_name"], orientation="h", text=data["label"],
        textposition="outside", cliponaxis=False, marker_color=_rank_colors(len(data), highlight_top=1),
        textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>Employees: %{x:,.0f}<extra></extra>",
    ))
    _layout(fig, title, 350, legend=False, margin=dict(l=left_m, r=50, t=48 if title else 18, b=18))
    fig.update_xaxes(visible=False, range=[0, float(data["headcount"].max()) * 1.22])
    fig.update_yaxes(title=None, tickfont=dict(size=11, color="#52514C"), automargin=True)
    return fig


def fig_salary_by_department(dept_df: pd.DataFrame, title: str = "Average salary by department") -> go.Figure:
    if dept_df is None or dept_df.empty:
        return _empty_figure(height=350)
    data = dept_df.sort_values("avg_salary", ascending=True).copy()
    data["label"] = data["avg_salary"].map(compact_money)
    left_m = _hbar_left_margin(data["department_name"], minimum=125, maximum=190)
    fig = go.Figure(go.Bar(
        x=data["avg_salary"], y=data["department_name"], orientation="h", text=data["label"],
        textposition="outside", cliponaxis=False, marker_color=_rank_colors(len(data), highlight_top=1),
        textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY),
        hovertemplate="<b>%{y}</b><br>Avg salary: $%{x:,.0f}<extra></extra>",
    ))
    _layout(fig, title, 350, legend=False, margin=dict(l=left_m, r=68, t=48 if title else 18, b=18))
    fig.update_xaxes(visible=False, range=[0, float(data["avg_salary"].max()) * 1.24])
    fig.update_yaxes(title=None, tickfont=dict(size=11, color="#52514C"), automargin=True)
    return fig


def fig_attendance_status(status_df: pd.DataFrame, title: str = "Attendance records by status") -> go.Figure:
    if status_df is None or status_df.empty:
        return _empty_figure(height=340)
    colors = {"Present": EMERALD, "Remote": "#5A93A0", "Leave": AMBER, "Absent": ROSE}
    return _donut(status_df, "status", "records", title, colors=colors, height=340, money=False, center_label="Records")


def fig_procurement_trend(monthly_po: pd.DataFrame, title: str = "Purchase spend and order volume") -> go.Figure:
    if monthly_po is None or monthly_po.empty:
        return _empty_figure(height=360)
    fig = make_subplots(specs=[[{"secondary_y": True}]])
    fig.add_trace(go.Bar(
        x=monthly_po["month_start"], y=monthly_po["spend"], name="Purchase spend", marker_color="#D4D0C7",
        hovertemplate="%{x|%b %Y}<br>Spend: $%{y:,.0f}<extra></extra>",
    ), secondary_y=False)
    fig.add_trace(go.Scatter(
        x=monthly_po["month_start"], y=monthly_po["orders"], name="Purchase orders", mode="lines+markers",
        line=dict(color=INDIGO, width=2.2), marker=dict(size=5, color=INDIGO, line=dict(color="white", width=1)),
        hovertemplate="%{x|%b %Y}<br>Orders: %{y:,.0f}<extra></extra>",
    ), secondary_y=True)
    _layout(fig, title, 360, margin=dict(l=62, r=58, t=52 if title else 34, b=44))
    ticks = _money_tick_vals([monthly_po["spend"]])
    if ticks:
        fig.update_yaxes(tickvals=ticks[0], ticktext=ticks[1], secondary_y=False, rangemode="tozero")
    else:
        fig.update_yaxes(tickprefix="$", tickformat=",.0f", secondary_y=False)
    fig.update_yaxes(
        showgrid=False, tickformat=",.0f", title_text="Orders", title_standoff=10,
        title_font=dict(size=11, color="#64748B"), secondary_y=True, rangemode="tozero",
    )
    fig.update_xaxes(showgrid=False, tickangle=0)
    return fig


def fig_supplier_performance(perf_df: pd.DataFrame, title: str = "Supplier performance: rating vs on-time delivery") -> go.Figure:
    if perf_df is None or perf_df.empty:
        return _empty_figure(height=400)
    data = perf_df.dropna(subset=["on_time_rate_pct"]).copy()
    if data.empty:
        return _empty_figure("No received purchase orders yet to measure on-time delivery", height=400)
    grade_colors = {"A": EMERALD, "B": "#5A93A0", "C": AMBER, "D": ROSE}
    fig = px.scatter(
        data, x="on_time_rate_pct", y="rating", size="total_spend", color="grade",
        hover_name="supplier_name", color_discrete_map=grade_colors,
        hover_data={"performance_score": ":.1f", "po_count": True, "on_time_rate_pct": ":.1f", "rating": ":.1f", "total_spend": ":$,.0f"},
        size_max=40, labels={"on_time_rate_pct": "On-time delivery (%)", "rating": "Quality rating (1–5)"},
    )
    fig.update_traces(marker=dict(line=dict(width=1.2, color="white"), opacity=0.88))
    _layout(fig, title, 400, margin=dict(l=68, r=24, t=52 if title else 34, b=54))
    avg_on_time = float(data["on_time_rate_pct"].mean())
    avg_rating = float(data["rating"].mean())
    fig.add_vline(x=avg_on_time, line_dash="dot", line_color="#C9C5BB", line_width=1.1)
    fig.add_hline(y=avg_rating, line_dash="dot", line_color="#C9C5BB", line_width=1.1)
    fig.update_xaxes(range=[0, 105], ticksuffix="%", title_standoff=10, title_font=dict(size=11.5, color="#475569"), automargin=True)
    fig.update_yaxes(range=[2.0, 5.25], dtick=0.5, tickformat=".1f", title_standoff=12, title_font=dict(size=11.5, color="#475569"), automargin=True)
    return fig


def fig_revenue_distribution(order_totals: pd.DataFrame, title: str = "Order value distribution") -> go.Figure:
    if order_totals is None or order_totals.empty:
        return _empty_figure()
    fig = px.histogram(order_totals, x="order_total", nbins=40, color_discrete_sequence=[INDIGO], labels={"order_total": "Order value (USD)"})
    fig.update_traces(marker_line_width=0, opacity=0.85, hovertemplate="$%{x:,.0f}<br>Orders: %{y:,.0f}<extra></extra>")
    _layout(fig, title, 320, legend=False, margin=dict(l=58, r=20, t=48 if title else 24, b=48))
    fig.update_yaxes(title_text="Orders", title_standoff=10)
    return fig


def fig_correlation_heatmap(corr: pd.DataFrame, title: str = "Correlation between monthly financial metrics") -> go.Figure:
    if corr is None or corr.empty:
        return _empty_figure()
    labels = {"revenue": "Revenue", "gross_profit": "Gross profit", "opex": "Operating expenses", "net_profit": "Net profit", "orders": "Orders"}
    display = corr.rename(index=labels, columns=labels)
    fig = px.imshow(display, text_auto=".2f", color_continuous_scale=["#FEF2F2", "#EEF2FF", "#4F46E5"], zmin=-1, zmax=1, aspect="auto")
    _layout(fig, title, 360, legend=False, margin=dict(l=120, r=24, t=48 if title else 24, b=48))
    fig.update_coloraxes(showscale=False)
    fig.update_xaxes(showgrid=False, automargin=True)
    fig.update_yaxes(showgrid=False, automargin=True)
    return fig


# ---------------------------------------------------------------------------
# Statistical summaries
# ---------------------------------------------------------------------------
def descriptive_stats(series: pd.Series) -> dict[str, float | None]:
    series = pd.to_numeric(series, errors="coerce").dropna()
    if series.empty:
        return {"count": 0, "mean": None, "std": None, "min": None, "p25": None, "median": None, "p75": None, "max": None}
    return {
        "count": int(series.count()),
        "mean": round(float(series.mean()), 2),
        "std": round(float(series.std()), 2) if len(series) > 1 else 0.0,
        "min": round(float(series.min()), 2),
        "p25": round(float(series.quantile(0.25)), 2),
        "median": round(float(series.median()), 2),
        "p75": round(float(series.quantile(0.75)), 2),
        "max": round(float(series.max()), 2),
    }


def eda_summary(bi: BusinessIntelligence) -> dict[str, Any]:
    """Statistical summaries used by the EDA page, notebook and report."""
    order_totals = an.order_totals(bi.sales)
    monthly = bi.monthly_finance()
    valid_sales = an.valid_sales(bi.sales)
    suppliers = bi.suppliers
    employees = bi.employees[bi.employees["status"] != "Terminated"] if not bi.employees.empty else bi.employees

    stats: dict[str, Any] = {
        "order_value": descriptive_stats(order_totals["order_total"]) if not order_totals.empty else descriptive_stats(pd.Series(dtype=float)),
        "monthly_revenue": descriptive_stats(monthly["revenue"]) if not monthly.empty else descriptive_stats(pd.Series(dtype=float)),
        "monthly_net_profit": descriptive_stats(monthly["net_profit"]) if not monthly.empty else descriptive_stats(pd.Series(dtype=float)),
        "monthly_opex": descriptive_stats(monthly["opex"]) if not monthly.empty else descriptive_stats(pd.Series(dtype=float)),
        "line_value": descriptive_stats(valid_sales["line_total"]) if not valid_sales.empty else descriptive_stats(pd.Series(dtype=float)),
        "salaries": descriptive_stats(employees["salary"]) if not employees.empty else descriptive_stats(pd.Series(dtype=float)),
        "expenses": descriptive_stats(bi.expenses["amount"]) if not bi.expenses.empty else descriptive_stats(pd.Series(dtype=float)),
        "supplier_ratings": descriptive_stats(suppliers["rating"]) if not suppliers.empty else descriptive_stats(pd.Series(dtype=float)),
        "purchase_order_value": descriptive_stats(bi.purchase_orders["total_amount"]) if not bi.purchase_orders.empty else descriptive_stats(pd.Series(dtype=float)),
    }

    corr = pd.DataFrame()
    if not monthly.empty and len(monthly) >= 2:
        columns = [column for column in ["revenue", "gross_profit", "opex", "net_profit", "orders"] if column in monthly.columns]
        corr = monthly[columns].corr(numeric_only=True).round(3)

    return {
        "stats": stats,
        "correlation": corr,
        "monthly_finance": monthly,
        "order_totals": order_totals,
        "sales_by_category": an.sales_by_category(bi.sales),
        "sales_by_region": an.sales_by_region(bi.sales),
        "top_products": an.sales_by_product(bi.sales, top=10),
        "expense_breakdown": an.expense_breakdown(bi.expenses),
        "inventory_by_warehouse": an.inventory_by_warehouse(bi.inventory),
        "employees_by_department": an.employees_by_department(bi.employees, bi.attendance),
        "supplier_performance": bi.supplier_performance(),
    }


# ---------------------------------------------------------------------------
# Static charts (Matplotlib / Seaborn) for PDF reports and the notebook
# ---------------------------------------------------------------------------
def _plt():
    plt.rcParams.update({
        "figure.facecolor": "white",
        "axes.facecolor": "white",
        "axes.edgecolor": "#E2E8F0",
        "axes.labelcolor": "#475569",
        "axes.titlecolor": "#0F172A",
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.grid": True,
        "grid.color": "#EEF2F7",
        "grid.linewidth": 0.8,
        "xtick.color": "#64748B",
        "ytick.color": "#64748B",
        "xtick.labelsize": 8,
        "ytick.labelsize": 8,
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "legend.frameon": False,
    })
    return plt


def _save(fig, path: str | Path | None) -> None:
    if path:
        fig.savefig(path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def static_sales_trend(monthly: pd.DataFrame, path: str | Path | None = None):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(8.2, 3.1))
    if monthly is None or monthly.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center", color="#94A3B8")
        ax.axis("off")
        _save(fig, path)
        return fig
    ax.fill_between(monthly["month_start"], monthly["revenue"], color=INDIGO, alpha=0.10)
    ax.plot(monthly["month_start"], monthly["revenue"], color=INDIGO, linewidth=2.2, marker="o", markersize=3, label="Revenue")
    ax.set_ylabel("Revenue (USD)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda value, _: f"${value / 1e6:.1f}M" if value >= 1e6 else f"${value / 1e3:.0f}K"))
    ax2 = ax.twinx()
    ax2.bar(monthly["month_start"], monthly["orders"], width=18, color="#C7D2FE", alpha=0.7, label="Orders")
    ax2.set_ylabel("Orders")
    ax2.grid(False)
    ax.set_title("Monthly revenue and order volume", loc="left")
    lines = ax.get_lines()[:1] + [matplotlib.patches.Patch(color="#C7D2FE", label="Orders")]
    ax.legend(lines, ["Revenue", "Orders"], loc="upper left", ncol=2)
    fig.autofmt_xdate(rotation=0, ha="center")
    fig.tight_layout()
    _save(fig, path)
    return fig


def static_finance_chart(finance: pd.DataFrame, path: str | Path | None = None):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(8.2, 3.1))
    if finance is None or finance.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center", color="#94A3B8")
        ax.axis("off")
        _save(fig, path)
        return fig
    x = np.arange(len(finance))
    width = 0.38
    ax.bar(x - width / 2, finance["revenue"], width, color="#C7D2FE", label="Revenue")
    ax.bar(x + width / 2, finance["opex"], width, color="#FDE68A", label="Operating expenses")
    ax.plot(x, finance["net_profit"], color=EMERALD, linewidth=2.2, marker="o", markersize=3, label="Net profit")
    ax.set_xticks(x[:: max(1, len(x) // 8)])
    ax.set_xticklabels(finance["month"].iloc[:: max(1, len(x) // 8)], rotation=0)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda value, _: f"${value / 1e6:.1f}M" if abs(value) >= 1e6 else f"${value / 1e3:.0f}K"))
    ax.set_title("Revenue, operating expenses and net profit", loc="left")
    ax.legend(loc="upper left", ncol=3)
    fig.tight_layout()
    _save(fig, path)
    return fig


def static_expense_chart(expense_df: pd.DataFrame, path: str | Path | None = None):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    if expense_df is None or expense_df.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center", color="#94A3B8")
        ax.axis("off")
        _save(fig, path)
        return fig
    data = expense_df.head(9).copy()
    colors = sns.color_palette("Blues_r", n_colors=len(data))
    ax.barh(data["category"][::-1], data["amount"][::-1], color=list(colors)[::-1], height=0.65)
    ax.set_xlabel("Amount (USD)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda value, _: f"${value / 1e6:.1f}M" if value >= 1e6 else f"${value / 1e3:.0f}K"))
    ax.set_title("Operating expenses by category", loc="left")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    _save(fig, path)
    return fig


def static_inventory_chart(wh_df: pd.DataFrame, path: str | Path | None = None):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.4, 3.0))
    if wh_df is None or wh_df.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center", color="#94A3B8")
        ax.axis("off")
        _save(fig, path)
        return fig
    data = wh_df.sort_values("stock_value", ascending=True)
    ax.barh(data["warehouse_name"], data["stock_value"], color=SKY, height=0.6)
    ax.set_xlabel("Inventory value at cost (USD)")
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda value, _: f"${value / 1e6:.2f}M" if value >= 1e6 else f"${value / 1e3:.0f}K"))
    ax.set_title("Inventory value by warehouse", loc="left")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    _save(fig, path)
    return fig


def static_hr_chart(dept_df: pd.DataFrame, path: str | Path | None = None):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.4, 3.1))
    if dept_df is None or dept_df.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center", color="#94A3B8")
        ax.axis("off")
        _save(fig, path)
        return fig
    data = dept_df.sort_values("headcount", ascending=True)
    bars = ax.barh(data["department_name"], data["headcount"], color=VIOLET, height=0.62)
    for bar, salary in zip(bars, data["avg_salary"]):
        ax.text(bar.get_width() + 0.15, bar.get_y() + bar.get_height() / 2, f"{int(bar.get_width())} staff", va="center", fontsize=8, color="#475569")
    ax.set_xlabel("Headcount")
    ax.set_title("Headcount by department (labels show staff count)", loc="left")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    _save(fig, path)
    return fig


def static_procurement_chart(perf_df: pd.DataFrame, path: str | Path | None = None):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(7.4, 3.2))
    if perf_df is None or perf_df.empty:
        ax.text(0.5, 0.5, "No data", ha="center", va="center", color="#94A3B8")
        ax.axis("off")
        _save(fig, path)
        return fig
    data = perf_df.head(10).sort_values("performance_score", ascending=True)
    grade_colors = {"A": EMERALD, "B": SKY, "C": AMBER, "D": ROSE}
    colors = [grade_colors.get(grade, SLATE) for grade in data["grade"]]
    ax.barh(data["supplier_name"], data["performance_score"], color=colors, height=0.62)
    ax.set_xlim(0, 110)
    ax.set_xlabel("Performance score (0-100)")
    ax.set_title("Top suppliers by composite performance score", loc="left")
    ax.grid(axis="y", visible=False)
    fig.tight_layout()
    _save(fig, path)
    return fig


def static_correlation_heatmap(finance: pd.DataFrame, path: str | Path | None = None):
    plt = _plt()
    fig, ax = plt.subplots(figsize=(6.4, 3.0))
    columns = [column for column in ["revenue", "gross_profit", "opex", "net_profit", "orders"] if column in finance.columns]
    if finance is None or finance.empty or len(finance) < 2 or not columns:
        ax.text(0.5, 0.5, "Not enough data", ha="center", va="center", color="#94A3B8")
        ax.axis("off")
        _save(fig, path)
        return fig
    corr = finance[columns].corr(numeric_only=True)
    labels = ["Revenue", "Gross profit", "Op. expenses", "Net profit", "Orders"][: len(columns)]
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="Blues", vmin=-1, vmax=1, square=True, cbar=False,
                xticklabels=labels, yticklabels=labels, ax=ax, annot_kws={"size": 8})
    ax.set_title("Correlation of monthly financial metrics", loc="left")
    ax.grid(False)
    fig.tight_layout()
    _save(fig, path)
    return fig


def save_static_charts(bi: BusinessIntelligence, out_dir: str | Path) -> dict[str, str]:
    """Generate all static report charts as PNG files and return their paths."""
    target = Path(out_dir)
    target.mkdir(parents=True, exist_ok=True)
    monthly = bi.monthly_sales()
    finance = bi.monthly_finance()
    paths = {
        "sales_trend": target / "sales_trend.png",
        "finance_trend": target / "finance_trend.png",
        "expenses": target / "expense_breakdown.png",
        "inventory": target / "inventory_by_warehouse.png",
        "hr": target / "hr_headcount.png",
        "procurement": target / "supplier_performance.png",
        "correlation": target / "correlation_heatmap.png",
    }
    static_sales_trend(monthly, paths["sales_trend"])
    static_finance_chart(finance, paths["finance_trend"])
    static_expense_chart(an.expense_breakdown(bi.expenses), paths["expenses"])
    static_inventory_chart(an.inventory_by_warehouse(bi.inventory), paths["inventory"])
    static_hr_chart(an.employees_by_department(bi.employees, bi.attendance), paths["hr"])
    static_procurement_chart(bi.supplier_performance(), paths["procurement"])
    static_correlation_heatmap(finance, paths["correlation"])
    return {name: str(path) for name, path in paths.items()}


def fig_recruitment_status(df: pd.DataFrame, title: str = "Recruitment campaigns by status") -> go.Figure:
    """Simple bar chart of recruitment campaigns by status."""
    if df is None or df.empty:
        return _empty_figure(height=340)
    status_colors = {"Closed": "#C8CCD0", "On Hold": AMBER, "Open": INDIGO}
    colors = [status_colors.get(str(status), BAR_MUTED) for status in df["status"]]
    fig = go.Figure(go.Bar(
        x=df["status"], y=df["roles"], text=df["roles"].astype(int), textposition="outside",
        marker_color=colors, cliponaxis=False, width=0.46,
        hovertemplate="<b>%{x}</b><br>%{y:,.0f} campaign(s)<extra></extra>",
    ))
    _layout(fig, title, 340, legend=False, margin=dict(l=24, r=24, t=44 if title else 28, b=44))
    fig.update_yaxes(visible=False, range=[0, float(df["roles"].max()) * 1.25])
    fig.update_xaxes(showgrid=False, linecolor="#DDDAD2", tickfont=dict(size=11.5, color="#52514C"), automargin=True)
    return fig


def fig_po_status(df: pd.DataFrame, title: str = "Purchase orders by status (value)") -> go.Figure:
    """Donut of purchase order value by status."""
    colors = {"Received": EMERALD, "Approved": "#64858E", "Pending": AMBER, "Delayed": ROSE, "Cancelled": "#C8CCD0"}
    return _donut(df, "status", "amount", title, colors=colors, height=360, money=True, center_label="Total value")


def fig_supplier_scores(perf_df: pd.DataFrame, title: str = "Supplier performance scores") -> go.Figure:
    """Horizontal bar chart of composite supplier performance scores."""
    if perf_df is None or perf_df.empty:
        return _empty_figure(height=400)
    data = perf_df.head(10).sort_values("performance_score", ascending=True).copy()
    data["label"] = data["performance_score"].map(lambda value: f"{float(value):.0f}")
    grade_colors = {"A": EMERALD, "B": "#5A93A0", "C": AMBER, "D": ROSE}
    fig = px.bar(
        data, x="performance_score", y="supplier_name", orientation="h", text="label",
        color="grade", color_discrete_map=grade_colors,
        hover_data={"performance_score": ":.1f", "rating": ":.1f", "on_time_rate_pct": ":.1f", "supplier_name": False},
    )
    fig.update_traces(textposition="outside", cliponaxis=False, textfont=dict(size=10.5, color="#52514C", family=FONT_FAMILY))
    left_m = _hbar_left_margin(data["supplier_name"], minimum=135, maximum=210)
    _layout(fig, title, 400, legend=True, margin=dict(l=left_m, r=48, t=52 if title else 34, b=20))
    fig.update_xaxes(visible=False, range=[0, 112])
    fig.update_yaxes(title=None, tickfont=dict(size=10.5, color="#52514C"), automargin=True)
    return fig
