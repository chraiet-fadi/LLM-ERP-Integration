"""Procurement Management page."""
from __future__ import annotations

import streamlit as st

from dashboard import components as ui
from dashboard.data import get_bi, get_bounds
from src import analytics as an
from src import eda
from src.formatting import compact_money, money, number, pct
from src.report_generator import export_csv


def render() -> None:
    ui.page_header(
        "Departments / Procurement",
        "Procurement Management",
        "Monitor purchase spend, supplier performance, delivery reliability and open purchase orders.",
    )
    min_date, max_date = get_bounds()
    if min_date is None or max_date is None:
        ui.empty_state("No procurement data available", "Generate the sample ERP database from Data Management.")
        return

    start, end, period_label = ui.date_range_selector("procurement", min_date, max_date, default="All time")
    bi = get_bi(start, end)
    po_period = bi.purchase_orders
    kpi = bi.procurement_kpis()
    performance = an.supplier_performance(po_period, bi.suppliers, as_of=bi.as_of)
    monthly = bi.monthly_procurement()
    status_df = an.po_status_breakdown(po_period)
    prepared = an.prepare_purchase_orders(bi.purchase_orders_all, as_of=bi.as_of)
    delayed = an.delayed_purchase_orders(bi.purchase_orders_all, as_of=bi.as_of)
    pending = prepared[prepared["is_pending"] == True].sort_values("expected_delivery_date") if not prepared.empty else prepared  # noqa: E712

    on_time_tone = "good" if (kpi["on_time_rate_pct"] or 0) >= 85 else "warn"
    cards = [
        {
            "label": "Purchase Value", "value": compact_money(kpi["total_purchase_value"]), "icon": "procurement", "accent": "#4F46E5",
            "delta": f"{number(kpi['po_count'])} purchase orders", "delta_tone": "flat",
            "note": f"Average {compact_money(kpi['avg_po_value'])} per order",
        },
        {
            "label": "Purchase Orders", "value": number(kpi["po_count"]), "icon": "orders", "accent": "#0EA5E9",
            "delta": f"{number(kpi['received_count'])} received", "delta_tone": "flat",
            "note": f"{kpi['supplier_count']} active suppliers · {kpi['cancelled_count']} cancelled",
        },
        {
            "label": "Pending Deliveries", "value": number(kpi["pending_count"]), "icon": "attendance", "accent": "#D97706",
            "delta": f"{compact_money(kpi['pending_value'])} open value", "delta_tone": "flat",
            "note": "Orders with status Pending or Approved",
        },
        {
            "label": "Delayed Orders", "value": number(kpi["delayed_count"]), "icon": "alert", "accent": "#E11D48",
            "delta": f"{compact_money(kpi['delayed_value'])} delayed value", "delta_tone": "bad" if kpi["delayed_count"] else "good",
            "note": "Currently past their expected delivery date",
        },
        {
            "label": "On-Time Delivery", "value": pct(kpi["on_time_rate_pct"]), "icon": "check", "accent": "#059669",
            "delta": f"{number(kpi['late_received_count'])} late receipt(s) historically", "delta_tone": on_time_tone,
            "note": "Received orders delivered on or before the expected date",
        },
        {
            "label": "Average Lead Time", "value": f"{kpi['avg_lead_time_days']:.1f} days" if kpi["avg_lead_time_days"] is not None else "n/a",
            "icon": "chart", "accent": "#7C3AED", "delta": "Order date to actual receipt", "delta_tone": "flat",
            "note": "Based on received purchase orders in the period",
        },
    ]
    ui.kpi_grid(cards, columns=3)
    st.caption(
        f"Selected period: {period_label}. Spend and supplier metrics follow the period; delayed and pending lists show all currently open orders regardless of period."
    )

    # ------------------------------------------------------------------ charts
    row1 = st.columns([1.5, 1], gap="medium")
    with row1[0]:
        ui.chart_card("Purchase spend and order volume", eda.fig_procurement_trend(monthly, title=""), "Monthly · selected period", key="proc_trend")
    with row1[1]:
        ui.chart_card("Purchase orders by status", eda.fig_po_status(status_df, title=""), "Order value · selected period", key="proc_status")
    row2 = st.columns([1.2, 1], gap="medium")
    with row2[0]:
        ui.chart_card("Supplier performance: rating vs on-time delivery", eda.fig_supplier_performance(performance, title=""), "Bubble size = total spend", key="proc_scatter")
    with row2[1]:
        ui.chart_card("Supplier performance scores", eda.fig_supplier_scores(performance, title=""), "Composite score (0-100)", key="proc_scores")

    # -------------------------------------------------------------------- tabs
    tab_overview, tab_suppliers, tab_orders = st.tabs(["Overview", "Suppliers", "Purchase orders"])

    with tab_overview:
        ui.section("Open orders needing attention", "Currently delayed and pending purchase orders across all periods.")
        col_delayed, col_pending = st.columns([1, 1], gap="medium")
        with col_delayed:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Delayed purchase orders</div>', unsafe_allow_html=True)
                if delayed.empty:
                    ui.empty_state("No delayed purchase orders", "Every open order is currently within its expected delivery date.")
                else:
                    delayed_table, delayed_config = ui.prepare_table(
                        delayed.head(15),
                        columns=["po_number", "supplier_name", "expected_delivery_date", "status", "total_amount", "delay_days"],
                        rename={
                            "po_number": "PO number", "supplier_name": "Supplier", "expected_delivery_date": "Expected",
                            "status": "Status", "total_amount": "Value", "delay_days": "Days late",
                        },
                        money_cols=["Value"], int_cols=["Days late"], date_cols=["Expected"],
                    )
                    ui.data_table(delayed_table, delayed_config, height=320)
        with col_pending:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Pending & approved purchase orders</div>', unsafe_allow_html=True)
                if pending.empty:
                    ui.empty_state("No pending purchase orders", "All purchase orders have been received or closed.")
                else:
                    pending_table, pending_config = ui.prepare_table(
                        pending.head(15)[["po_number", "supplier_name", "expected_delivery_date", "status", "total_amount"]],
                        columns=["po_number", "supplier_name", "expected_delivery_date", "status", "total_amount"],
                        rename={
                            "po_number": "PO number", "supplier_name": "Supplier", "expected_delivery_date": "Expected",
                            "status": "Status", "total_amount": "Value",
                        },
                        money_cols=["Value"], date_cols=["Expected"],
                    )
                    ui.data_table(pending_table, pending_config, height=320)

        ui.section("Monthly procurement & status", "Purchase spend and order counts by month for the selected period.")
        col_a, col_b = st.columns([1.3, 1], gap="medium")
        with col_a:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Monthly purchase spend</div>', unsafe_allow_html=True)
                monthly_table, monthly_config = ui.prepare_table(
                    monthly, rename={"month": "Month", "spend": "Spend", "orders": "Orders"},
                    money_cols=["Spend"], int_cols=["Orders"],
                )
                ui.data_table(monthly_table, monthly_config, height=330)
        with col_b:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Purchase order status</div>', unsafe_allow_html=True)
                status_table, status_config = ui.prepare_table(
                    status_df, rename={"status": "Status", "orders": "Orders", "amount": "Amount"},
                    money_cols=["Amount"], int_cols=["Orders"],
                )
                ui.data_table(status_table, status_config, height=330)
        st.download_button("Export monthly procurement (CSV)", data=export_csv(monthly), file_name=f"procurement_monthly_{start}_{end}.csv", mime="text/csv", key="proc_monthly_download")

    with tab_suppliers:
        ui.section("Supplier scorecard", "Composite score = 60% quality rating + 40% on-time delivery (rating only when no receipts exist).")
        col_filters = st.columns([1, 1.6, 1.4], vertical_alignment="bottom")
        with col_filters[0]:
            grade_options = ["All grades"] + sorted(performance["grade"].dropna().unique().tolist()) if not performance.empty else ["All grades"]
            grade = st.selectbox("Grade", grade_options, key="proc_grade")
        with col_filters[1]:
            search = st.text_input("Search supplier", placeholder="e.g. NovaTech", key="proc_supplier_search")
        view = performance.copy()
        if grade != "All grades":
            view = view[view["grade"] == grade]
        if search.strip():
            view = view[view["supplier_name"].astype(str).str.lower().str.contains(search.strip().lower(), regex=False)]
        with col_filters[2]:
            st.download_button("Export supplier scorecard (CSV)", data=export_csv(view), file_name="supplier_performance.csv", mime="text/csv", key="proc_supplier_download", width="stretch")
        table, config = ui.prepare_table(
            view,
            columns=["supplier_name", "category", "country", "rating", "performance_score", "grade", "po_count", "total_spend", "spend_share_pct", "on_time_rate_pct", "delayed_orders", "avg_lead_time_days"],
            rename={
                "supplier_name": "Supplier", "category": "Category", "country": "Country", "rating": "Rating (1-5)",
                "performance_score": "Score", "grade": "Grade", "po_count": "Orders", "total_spend": "Total spend",
                "spend_share_pct": "Spend share", "on_time_rate_pct": "On-time rate", "delayed_orders": "Late/delayed orders",
                "avg_lead_time_days": "Avg lead time (days)",
            },
            money_cols=["Total spend"], pct_cols=["Spend share", "On-time rate"], int_cols=["Orders", "Late/delayed orders"],
        )
        ui.data_table(table, config, height=430, key="proc_supplier_table", empty_message="No suppliers match the filters")
        st.caption("'Late/delayed orders' counts purchase orders delivered after the expected date plus orders currently marked as Delayed.")

    with tab_orders:
        ui.section("Purchase order register", "Search and filter purchase orders for the selected period.")
        po_view_all = prepared.copy()
        if not po_view_all.empty:
            po_view_all = an.filter_by_date(po_view_all, "order_date", start, end)
        filter_cols = st.columns([1, 1.2, 1.6, 1.2], vertical_alignment="bottom")
        with filter_cols[0]:
            status_options = ["All statuses"] + sorted(po_view_all["status"].dropna().unique().tolist()) if not po_view_all.empty else ["All statuses"]
            status_choice = st.selectbox("Status", status_options, key="proc_po_status")
        with filter_cols[1]:
            supplier_options = ["All suppliers"] + sorted(po_view_all["supplier_name"].dropna().unique().tolist()) if not po_view_all.empty else ["All suppliers"]
            supplier_choice = st.selectbox("Supplier", supplier_options, key="proc_po_supplier")
        with filter_cols[2]:
            po_search = st.text_input("Search PO number or supplier", placeholder="e.g. PO-2026 or NovaTech", key="proc_po_search")
        view = po_view_all
        if status_choice != "All statuses":
            view = view[view["status"] == status_choice]
        if supplier_choice != "All suppliers":
            view = view[view["supplier_name"] == supplier_choice]
        if po_search.strip():
            needle = po_search.strip().lower()
            view = view[
                view["po_number"].astype(str).str.lower().str.contains(needle, regex=False)
                | view["supplier_name"].astype(str).str.lower().str.contains(needle, regex=False)
            ]
        with filter_cols[3]:
            st.download_button("Export purchase orders (CSV)", data=export_csv(view), file_name=f"purchase_orders_{start}_{end}.csv", mime="text/csv", key="proc_po_download", width="stretch")
        table, config = ui.prepare_table(
            view.head(400),
            columns=["po_number", "supplier_name", "order_date", "expected_delivery_date", "actual_delivery_date", "status", "total_amount", "delay_days"],
            rename={
                "po_number": "PO number", "supplier_name": "Supplier", "order_date": "Order date",
                "expected_delivery_date": "Expected", "actual_delivery_date": "Received", "status": "Status",
                "total_amount": "Value", "delay_days": "Days late",
            },
            money_cols=["Value"], int_cols=["Days late"], date_cols=["Order date", "Expected", "Received"],
        )
        st.caption(f"{len(view):,} purchase order(s) match the filters. Showing up to 400 rows; the CSV export contains all matching rows.")
        ui.data_table(table, config, height=430, key="proc_po_table", empty_message="No purchase orders match the filters")
