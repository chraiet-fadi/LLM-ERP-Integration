"""Sales Management page."""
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
        "Departments / Sales",
        "Sales Management",
        "Monitor revenue, order volume, product performance and customer concentration across regions.",
    )
    min_date, max_date = get_bounds()
    if min_date is None or max_date is None:
        ui.empty_state("No sales data available", "Generate the sample ERP database or import sales orders from Data Management.")
        return

    start, end, period_label = ui.date_range_selector("sales", min_date, max_date, default="All time")
    bi = get_bi(start, end)
    all_sales = bi.sales_all

    regions = ["All regions"] + sorted(all_sales["region"].dropna().unique().tolist()) if not all_sales.empty else ["All regions"]
    categories = ["All categories"] + sorted(all_sales["category"].dropna().unique().tolist()) if not all_sales.empty else ["All categories"]
    filter_cols = st.columns([1, 1, 2.2], vertical_alignment="bottom")
    with filter_cols[0]:
        region = st.selectbox("Region", regions, key="sales_region")
    with filter_cols[1]:
        category = st.selectbox("Category", categories, key="sales_category")

    scope = all_sales
    if region != "All regions":
        scope = scope[scope["region"] == region]
    if category != "All categories":
        scope = scope[scope["category"] == category]
    period_sales = an.filter_by_date(scope, "order_date", start, end)

    kpi = an.kpi_sales(scope, start, end, reference_date=bi.reference_date())
    monthly = an.monthly_sales(period_sales, months=12)
    products = an.sales_by_product(period_sales, top=10)
    by_region = an.sales_by_region(period_sales)
    by_category = an.sales_by_category(period_sales)
    customers = an.top_customers(period_sales, top=10)
    transactions = an.sales_transactions(period_sales)

    growth = kpi["growth_pct"]
    growth_tone = "flat" if growth is None else ("up" if growth >= 0 else "down")
    margin_tone = "good" if (kpi["gross_margin_pct"] or 0) >= 40 else "warn"
    cards = [
        {
            "label": "Revenue", "value": compact_money(kpi["revenue"]), "icon": "revenue", "accent": "#4F46E5",
            "delta": "No prior-year comparison" if growth is None else f"{growth:+.1f}% vs prior 12 months",
            "delta_tone": growth_tone, "note": f"{period_label}",
        },
        {
            "label": "Orders", "value": number(kpi["orders"]), "icon": "orders", "accent": "#0EA5E9",
            "delta": f"{number(kpi['units'])} units sold", "delta_tone": "flat",
            "note": f"{number(kpi['unique_customers'])} customers · {number(kpi['unique_products'])} products",
        },
        {
            "label": "Average Order Value", "value": money(kpi["aov"]), "icon": "chart", "accent": "#7C3AED",
            "delta": f"Avg discount {pct(kpi['avg_discount_pct'])}", "delta_tone": "flat",
            "note": f"{number(kpi['orders'])} orders in scope",
        },
        {
            "label": "Gross Profit", "value": compact_money(kpi["gross_profit"]), "icon": "profit", "accent": "#059669",
            "delta": f"{pct(kpi['gross_margin_pct'])} gross margin", "delta_tone": margin_tone,
            "note": f"Cost of goods sold {compact_money(kpi['cogs'])}",
        },
        {
            "label": "Revenue Growth", "value": pct(growth, signed=True) if growth is not None else "n/a", "icon": "trend", "accent": "#D97706",
            "delta": "Latest 12 months vs prior 12 months", "delta_tone": growth_tone,
            "note": f"{compact_money(kpi['revenue_previous_12m'])} → {compact_money(kpi['revenue_latest_12m'])}",
        },
        {
            "label": "Cancelled Orders", "value": number(kpi["cancelled_orders"]), "icon": "alert", "accent": "#E11D48",
            "delta": "Excluded from revenue", "delta_tone": "flat",
            "note": f"{number(kpi['units'])} units sold in valid orders",
        },
    ]
    ui.kpi_grid(cards, columns=3)

    if period_sales.empty:
        ui.insight("No sales match the current filters", "Try a wider period or reset the region and category filters.", tone="warn", icon_name="alert")
        return

    # ------------------------------------------------------------------ charts
    row1 = st.columns([1.75, 1], gap="medium")
    with row1[0]:
        ui.chart_card("Revenue and order volume", eda.fig_sales_trend(monthly, title=""), "Monthly · latest 12 months", key="sales_trend")
    with row1[1]:
        ui.chart_card("Revenue by region", eda.fig_revenue_by_region(by_region, title=""), "Selected period", key="sales_region_chart")

    row2 = st.columns([1.25, 1], gap="medium")
    with row2[0]:
        ui.chart_card("Top products by revenue", eda.fig_top_products(products, title=""), "Selected period", key="sales_top_products")
    with row2[1]:
        ui.chart_card("Revenue by category", eda.fig_category_bar(by_category, title=""), "Selected period", key="sales_category_chart")

    # --------------------------------------------------- products & customers
    ui.section("Customers & product mix", "Top customers and best-selling products for the selected period.")
    left, right = st.columns([1, 1], gap="medium")
    with left:
        ui.chart_card("Top customers by revenue", eda.fig_top_customers(customers, title=""), "Selected period", key="sales_top_customers")
    with right:
        with st.container(border=True):
            st.markdown('<div class="section-title-sm">Top products</div>', unsafe_allow_html=True)
            product_table, product_config = ui.prepare_table(
                products,
                columns=["product_name", "category", "revenue", "units", "orders", "profit", "margin_pct", "revenue_share_pct"],
                rename={
                    "product_name": "Product", "category": "Category", "revenue": "Revenue", "units": "Units",
                    "orders": "Orders", "profit": "Gross profit", "margin_pct": "Margin", "revenue_share_pct": "Revenue share",
                },
                money_cols=["Revenue", "Gross profit"], pct_cols=["Margin", "Revenue share"], int_cols=["Units", "Orders"],
            )
            ui.data_table(product_table, product_config, height=430)
        with st.container(border=True):
            st.markdown('<div class="section-title-sm">Top customers</div>', unsafe_allow_html=True)
            customer_table, customer_config = ui.prepare_table(
                customers,
                columns=["customer_name", "region", "industry", "revenue", "orders", "aov", "revenue_share_pct"],
                rename={
                    "customer_name": "Customer", "region": "Region", "industry": "Industry", "revenue": "Revenue",
                    "orders": "Orders", "aov": "Avg order", "revenue_share_pct": "Revenue share",
                },
                money_cols=["Revenue", "Avg order"], pct_cols=["Revenue share"], int_cols=["Orders"],
            )
            ui.data_table(customer_table, customer_config, height=340)

    # ---------------------------------------------------------- transactions
    ui.section("Sales transactions", "Order-level records for the selected period, region and category.")
    tx_cols = st.columns([1, 1.6, 1.4], vertical_alignment="bottom")
    with tx_cols[0]:
        status_options = ["All statuses"] + sorted(transactions["status"].unique().tolist())
        status_filter = st.selectbox("Order status", status_options, key="sales_status_filter")
    with tx_cols[1]:
        search = st.text_input("Search order number or customer", placeholder="e.g. SO-2026 or Atlas", key="sales_search")
    view = transactions.copy()
    if status_filter != "All statuses":
        view = view[view["status"] == status_filter]
    if search.strip():
        needle = search.strip().lower()
        mask = view["order_number"].astype(str).str.lower().str.contains(needle, regex=False) | view["customer_name"].astype(str).str.lower().str.contains(needle, regex=False)
        view = view[mask]

    tx_table, tx_config = ui.prepare_table(
        view.head(500),
        columns=["order_number", "order_date", "customer_name", "region", "status", "items", "units", "order_total"],
        rename={
            "order_number": "Order", "order_date": "Date", "customer_name": "Customer", "region": "Region",
            "status": "Status", "items": "Lines", "units": "Units", "order_total": "Order value",
        },
        money_cols=["Order value"], int_cols=["Lines", "Units"], date_cols=["Date"],
    )
    with tx_cols[2]:
        st.download_button(
            "Export transactions (CSV)", data=export_csv(view), file_name=f"sales_transactions_{start}_{end}.csv",
            mime="text/csv", key="sales_download", width="stretch",
        )
    st.caption(f"{len(view):,} order(s) match the current filters. Showing up to 500 rows; the CSV export contains all matching rows.")
    ui.data_table(tx_table, tx_config, height=430, key="sales_tx_table", empty_message="No transactions match the current filters")
