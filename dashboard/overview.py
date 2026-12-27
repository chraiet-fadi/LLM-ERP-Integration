"""Executive Dashboard page."""
from __future__ import annotations

import streamlit as st

from dashboard import components as ui
from dashboard.data import get_bi, get_bounds
from src import analytics as an
from src import eda
from src.formatting import compact_money, money, number, pct


def render() -> None:
    head_left, head_right = st.columns([4.6, 1.4], vertical_alignment="center")
    with head_left:
        ui.page_header(
            "Workspace / Executive",
            "Executive Dashboard",
            "A consolidated view of revenue, profitability, inventory, workforce and procurement performance.",
        )
    with head_right:
        if st.button("Ask the AI Assistant", type="primary", width="stretch", key="overview_open_assistant"):
            st.session_state["nav"] = "AI Business Assistant"
            st.rerun()

    min_date, max_date = get_bounds()
    if min_date is None or max_date is None:
        ui.empty_state("No ERP data available", "Open Data Management and generate the sample ERP database to get started.")
        return

    start, end, period_label = ui.date_range_selector("overview", min_date, max_date, default="All time")
    bi = get_bi(start, end)
    kpis = bi.all_kpis()
    sales, inv, fin, hr, proc = kpis["sales"], kpis["inventory"], kpis["finance"], kpis["hr"], kpis["procurement"]

    growth = sales["growth_pct"]
    growth_tone = "flat" if growth is None else ("up" if growth >= 0 else "down")
    growth_text = "No prior-year comparison" if growth is None else f"{growth:+.1f}% vs prior 12 months"
    margin = fin["net_margin_pct"]
    margin_tone = "good" if (margin is not None and margin >= 10) else ("warn" if margin is not None else "flat")
    open_purchases = proc["pending_count"] + proc["delayed_count"]
    open_purchase_value = proc["pending_value"] + proc["delayed_value"]

    cards = [
        {
            "label": "Total Revenue", "value": compact_money(sales["revenue"]), "icon": "revenue", "accent": "#4F46E5",
            "delta": growth_text, "delta_tone": growth_tone,
            "note": f"{number(sales['orders'])} orders · AOV {money(sales['aov'])}",
        },
        {
            "label": "Net Profit", "value": compact_money(fin["net_profit"]), "icon": "profit", "accent": "#059669",
            "delta": f"{pct(margin)} net margin", "delta_tone": margin_tone,
            "note": f"Gross margin {pct(fin['gross_margin_pct'])} · opex {compact_money(fin['opex'])}",
        },
        {
            "label": "Total Orders", "value": number(sales["orders"]), "icon": "orders", "accent": "#0EA5E9",
            "delta": f"{number(sales['units'])} units sold", "delta_tone": "flat",
            "note": f"{number(sales['unique_customers'])} customers · {number(sales['unique_products'])} products",
        },
        {
            "label": "Total Employees", "value": number(hr["total_employees"]), "icon": "users", "accent": "#7C3AED",
            "delta": f"{hr['open_positions']} open position(s)", "delta_tone": "flat",
            "note": f"Average salary {compact_money(hr['avg_salary'])} · attendance {pct(hr['attendance_rate'])}",
        },
        {
            "label": "Inventory Value", "value": compact_money(inv["inventory_value"]), "icon": "inventory", "accent": "#D97706",
            "delta": f"{inv['low_stock_products']} low · {inv['out_of_stock_products']} out of stock",
            "delta_tone": "bad" if inv["out_of_stock_products"] > 0 else ("warn" if inv["low_stock_products"] > 0 else "good"),
            "note": f"{number(inv['total_units'])} units · turnover {inv['stock_turnover']:.1f}x" if inv["stock_turnover"] else f"{number(inv['total_units'])} units on hand",
        },
        {
            "label": "Pending Purchases", "value": number(open_purchases), "icon": "procurement", "accent": "#0D9488",
            "delta": f"{proc['delayed_count']} delayed", "delta_tone": "bad" if proc["delayed_count"] > 0 else "good",
            "note": f"{compact_money(open_purchase_value)} open value · on-time {pct(proc['on_time_rate_pct'])}",
        },
        {
            "label": "Outstanding Receivables", "value": compact_money(fin["outstanding"]), "icon": "invoice", "accent": "#E11D48",
            "delta": f"{compact_money(fin['overdue_amount'])} overdue", "delta_tone": "bad" if fin["overdue_amount"] > 0 else "good",
            "note": f"{number(fin['overdue_count'])} overdue invoices · collection rate {pct(fin['collection_rate_pct'])}",
        },
        {
            "label": "Attendance Rate", "value": pct(hr["attendance_rate"]), "icon": "attendance", "accent": "#6366F1",
            "delta": f"{hr['new_hires_12m']} new hires in 12 months", "delta_tone": "flat",
            "note": f"{number(hr['attendance_records'])} attendance records · {hr['departments']} departments",
        },
    ]
    ui.kpi_grid(cards, columns=4)

    st.caption(
        f"Selected period: {period_label}. Sales, finance and procurement KPIs follow this period; inventory and workforce are current snapshots. "
        "Receivables reflect all open invoices as of today."
    )

    # ------------------------------------------------------------- charts row 1
    finance_monthly = bi.monthly_finance(months=12)
    region_df = an.sales_by_region(bi.sales)
    category_df = an.sales_by_category(bi.sales)
    row1 = st.columns([1.7, 1], gap="medium")
    with row1[0]:
        ui.chart_card(
            "Revenue, expenses and net profit",
            eda.fig_revenue_profit_trend(finance_monthly, title=""),
            "Monthly · latest 12 months of the selected period",
            key="overview_fin_trend",
        )
    with row1[1]:
        ui.chart_card(
            "Revenue by region",
            eda.fig_revenue_by_region(region_df, title=""),
            f"Selected period · {period_label}",
            key="overview_region",
        )

    row2 = st.columns([1.2, 1], gap="medium")
    with row2[0]:
        ui.chart_card(
            "Revenue by product category",
            eda.fig_category_bar(category_df, title=""),
            "Selected period",
            key="overview_category",
        )
    with row2[1]:
        ui.chart_card(
            "Inventory health",
            eda.fig_inventory_status(bi.inventory, title=""),
            "Warehouse records by stock status (current snapshot)",
            key="overview_inventory",
        )

    # ------------------------------------------------------- alerts & insights
    ui.section("Business alerts & AI recommendations", "Rule-based signals calculated from current ERP records.")
    alerts = bi.alerts()
    recommendations = bi.recommendations(limit=3)
    col_alerts, col_recs = st.columns([1.05, 1], gap="medium")
    with col_alerts:
        with st.container(border=True):
            critical_count = sum(1 for a in alerts if str(a.get("severity", "")).lower() in ("critical", "high"))
            badge_tone = "critical" if critical_count else "low"
            badge_text = f"{len(alerts)} active" if alerts else "All clear"
            st.markdown(
                f'<div class="card-head-row"><div class="section-title-sm" style="margin:0">Business alerts</div>'
                f'{ui.pill(badge_text, badge_tone)}</div>',
                unsafe_allow_html=True,
            )
            ui.alert_list(alerts, limit=5)
            if len(alerts) > 5:
                st.caption(f"+ {len(alerts) - 5} more alert(s) — see the module pages for details.")
    with col_recs:
        with st.container(border=True):
            st.markdown(
                f'<div class="card-head-row"><div class="section-title-sm" style="margin:0">Top recommendations</div>'
                f'{ui.pill(f"{len(recommendations)} prioritised", "info")}</div>',
                unsafe_allow_html=True,
            )
            if recommendations:
                for index, rec in enumerate(recommendations, start=1):
                    ui.rec_card(rec, index=index)
                st.caption("Recommendations are rule-based suggestions derived from current metrics, not predictions.")
            else:
                ui.empty_state("No recommendations triggered", "All monitored rules are within thresholds.")

    # ------------------------------------------------------- recent activities
    ui.section("Recent business activity", "Latest sales orders, purchase orders, payments and new hires.")
    activity = bi.recent_activity(limit=9)
    table, config = ui.prepare_table(
        activity,
        columns=["date", "type", "reference", "description", "amount", "status"],
        rename={"date": "Date", "type": "Type", "reference": "Reference", "description": "Description", "amount": "Amount", "status": "Status"},
        money_cols=["Amount"],
        date_cols=["Date"],
    )
    ui.data_table(table, config, height=360, empty_message="No recent activity recorded")
