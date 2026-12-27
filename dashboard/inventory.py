"""Inventory Management page."""
from __future__ import annotations

import streamlit as st

from dashboard import components as ui
from dashboard.data import get_bi
from src import analytics as an
from src import eda
from src.formatting import compact_money, money, number, pct
from src.report_generator import export_csv


def render() -> None:
    ui.page_header(
        "Departments / Inventory",
        "Inventory Management",
        "Track stock levels, inventory valuation, low-stock alerts and movement history across warehouses.",
    )
    bi = get_bi()
    if bi.inventory.empty:
        ui.empty_state("No inventory data available", "Generate the sample ERP database from Data Management.")
        return

    inventory_all = bi.inventory
    categories = ["All categories"] + sorted(inventory_all["category"].dropna().unique().tolist())
    warehouses = ["All warehouses"] + sorted(inventory_all["warehouse_name"].dropna().unique().tolist())
    statuses = ["All statuses", "Healthy", "Low Stock", "Out of Stock"]
    filter_cols = st.columns([1, 1, 1, 2], vertical_alignment="bottom")
    with filter_cols[0]:
        category = st.selectbox("Category", categories, key="inv_category")
    with filter_cols[1]:
        warehouse = st.selectbox("Warehouse", warehouses, key="inv_warehouse")
    with filter_cols[2]:
        status_filter = st.selectbox("Stock status", statuses, key="inv_status")

    inventory = inventory_all
    if category != "All categories":
        inventory = inventory[inventory["category"] == category]
    if warehouse != "All warehouses":
        inventory = inventory[inventory["warehouse_name"] == warehouse]
    if status_filter != "All statuses":
        inventory = inventory[inventory["stock_status"] == status_filter]

    kpi = an.kpi_inventory(inventory, annual_cogs=bi._annual_cogs())
    by_warehouse = an.inventory_by_warehouse(inventory)
    by_category = an.inventory_by_category(inventory)
    alerts = an.stock_alerts(inventory)
    total_records = max(1, len(inventory))

    cards = [
        {
            "label": "Stock on Hand", "value": number(kpi["total_units"]), "icon": "inventory", "accent": "#4F46E5",
            "delta": f"{number(kpi['total_skus'])} SKUs", "delta_tone": "flat",
            "note": f"Across {kpi['locations']} warehouse(s)",
        },
        {
            "label": "Inventory Value", "value": compact_money(kpi["inventory_value"]), "icon": "profit", "accent": "#D97706",
            "delta": f"{compact_money(kpi['retail_value'])} at retail", "delta_tone": "flat",
            "note": f"Potential margin {compact_money(kpi['potential_margin'])}",
        },
        {
            "label": "Low-Stock Products", "value": number(kpi["low_stock_products"]), "icon": "alert", "accent": "#F59E0B",
            "delta": f"{kpi['low_stock_rows']} warehouse record(s)", "delta_tone": "warn" if kpi["low_stock_rows"] else "good",
            "note": "At or below reorder level",
        },
        {
            "label": "Out-of-Stock Products", "value": number(kpi["out_of_stock_products"]), "icon": "alert", "accent": "#E11D48",
            "delta": f"{kpi['out_of_stock_rows']} warehouse record(s)", "delta_tone": "bad" if kpi["out_of_stock_rows"] else "good",
            "note": "Zero units on hand",
        },
        {
            "label": "Stock Turnover", "value": f"{kpi['stock_turnover']:.2f}x" if kpi["stock_turnover"] is not None else "n/a",
            "icon": "trend", "accent": "#0D9488", "delta": "Annual COGS / inventory value", "delta_tone": "flat",
            "note": "Based on the latest 12 months of sales",
        },
        {
            "label": "Healthy Records", "value": number(kpi["healthy_rows"]), "icon": "check", "accent": "#059669",
            "delta": f"{pct(kpi['healthy_rows'] / total_records * 100)} of records", "delta_tone": "good",
            "note": "Stock above reorder level",
        },
    ]
    ui.kpi_grid(cards, columns=3)
    st.caption("Inventory is a current snapshot and is not affected by the date range used on other pages.")

    # ------------------------------------------------------------------ charts
    row = st.columns([1.3, 1], gap="medium")
    with row[0]:
        ui.chart_card("Inventory value by warehouse", eda.fig_inventory_warehouse(by_warehouse, title=""), "At cost · current snapshot", key="inv_warehouse_chart")
    with row[1]:
        ui.chart_card("Stock health", eda.fig_inventory_status(inventory, title=""), "Warehouse records by stock status", key="inv_status_chart")

    # -------------------------------------------------------------------- tabs
    tab_position, tab_alerts, tab_movements = st.tabs(["Stock position", "Restock alerts", "Stock movements"])

    with tab_position:
        ui.section("Warehouse & category position", "Inventory distribution for the current filters.")
        col_a, col_b = st.columns([1, 1], gap="medium")
        with col_a:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">By warehouse</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    by_warehouse,
                    columns=["warehouse_name", "warehouse_city", "skus", "units", "stock_value", "low_stock_rows", "out_of_stock_rows"],
                    rename={
                        "warehouse_name": "Warehouse", "warehouse_city": "City", "skus": "SKUs", "units": "Units",
                        "stock_value": "Stock value", "low_stock_rows": "Low stock", "out_of_stock_rows": "Out of stock",
                    },
                    money_cols=["Stock value"], int_cols=["SKUs", "Units", "Low stock", "Out of stock"],
                )
                ui.data_table(table, config, height=300)
        with col_b:
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">By category</div>', unsafe_allow_html=True)
                table, config = ui.prepare_table(
                    by_category,
                    columns=["category", "skus", "units", "stock_value", "retail_value", "low_stock_rows"],
                    rename={
                        "category": "Category", "skus": "SKUs", "units": "Units", "stock_value": "Stock value",
                        "retail_value": "Retail value", "low_stock_rows": "Low stock",
                    },
                    money_cols=["Stock value", "Retail value"], int_cols=["SKUs", "Units", "Low stock"],
                )
                ui.data_table(table, config, height=300)

        ui.section("Product availability", "Search products and review stock levels by warehouse.")
        search = st.text_input("Search product, SKU or warehouse", placeholder="e.g. Monitor, ELC-001, WH-Atlanta", key="inv_search")
        availability = inventory.copy()
        if search.strip():
            needle = search.strip().lower()
            mask = (
                availability["product_name"].astype(str).str.lower().str.contains(needle, regex=False)
                | availability["sku"].astype(str).str.lower().str.contains(needle, regex=False)
                | availability["warehouse_name"].astype(str).str.lower().str.contains(needle, regex=False)
            )
            availability = availability[mask]
        table, config = ui.prepare_table(
            availability,
            columns=["product_name", "sku", "category", "warehouse_name", "quantity_on_hand", "reorder_level", "max_stock_level", "stock_status", "unit_cost", "stock_value"],
            rename={
                "product_name": "Product", "sku": "SKU", "category": "Category", "warehouse_name": "Warehouse",
                "quantity_on_hand": "On hand", "reorder_level": "Reorder level", "max_stock_level": "Max level",
                "stock_status": "Status", "unit_cost": "Unit cost", "stock_value": "Stock value",
            },
            money_cols=["Unit cost", "Stock value"], int_cols=["On hand", "Reorder level", "Max level"],
        )
        st.download_button("Export inventory (CSV)", data=export_csv(availability), file_name="inventory.csv", mime="text/csv", key="inv_download")
        ui.data_table(table, config, height=420, key="inv_availability", empty_message="No inventory records match the filters")

    with tab_alerts:
        ui.section("Restock recommendations", "Low-stock and out-of-stock warehouse records with suggested order quantities.")
        if alerts.empty:
            ui.insight("All products are above their reorder levels", "No replenishment is required for the current filters.", tone="success", icon_name="check")
        else:
            critical = int((alerts["priority"] == "Critical").sum())
            high = int((alerts["priority"] == "High").sum())
            estimated_cost = float(alerts["estimated_order_cost"].sum())
            ui.insight(
                "Replenishment needed",
                f"<b>{len(alerts)}</b> warehouse record(s) need attention: <b>{critical}</b> out of stock and <b>{high}</b> at or below the reorder level. "
                f"Estimated total replenishment cost: <b>{money(estimated_cost)}</b>. Suggested quantities are calculated as twice the reorder level minus stock on hand.",
                tone="danger" if critical else "warn",
                icon_name="alert",
            )
            st.write("")
            table, config = ui.prepare_table(
                alerts,
                columns=["priority", "product_name", "sku", "category", "warehouse_name", "quantity_on_hand", "reorder_level", "shortage_units", "suggested_order_qty", "estimated_order_cost"],
                rename={
                    "priority": "Priority", "product_name": "Product", "sku": "SKU", "category": "Category",
                    "warehouse_name": "Warehouse", "quantity_on_hand": "On hand", "reorder_level": "Reorder level",
                    "shortage_units": "Shortage", "suggested_order_qty": "Suggested order", "estimated_order_cost": "Estimated cost",
                },
                money_cols=["Estimated cost"], int_cols=["On hand", "Reorder level", "Shortage", "Suggested order"],
            )
            st.download_button("Export restock list (CSV)", data=export_csv(alerts), file_name="restock_recommendations.csv", mime="text/csv", key="inv_alerts_download")
            ui.data_table(table, config, height=420, key="inv_alerts_table")

    with tab_movements:
        ui.section("Stock movement history", "Latest 500 stock movements recorded in the ERP database.")
        movements = bi.movements.copy() if bi.movements is not None else None
        if movements is None or movements.empty:
            ui.empty_state("No stock movements recorded")
        else:
            movement_cols = st.columns([1, 1.6, 2], vertical_alignment="bottom")
            with movement_cols[0]:
                movement_type = st.selectbox("Movement type", ["All types"] + sorted(movements["movement_type"].unique().tolist()), key="inv_movement_type")
            with movement_cols[1]:
                movement_search = st.text_input("Search product or reference", placeholder="e.g. Monitor or SO-2026", key="inv_movement_search")
            view = movements
            if movement_type != "All types":
                view = view[view["movement_type"] == movement_type]
            if movement_search.strip():
                needle = movement_search.strip().lower()
                view = view[
                    view["product_name"].astype(str).str.lower().str.contains(needle, regex=False)
                    | view["reference"].astype(str).str.lower().str.contains(needle, regex=False)
                ]
            summary = an.stock_movement_summary(movements)
            summary_table, summary_config = ui.prepare_table(
                summary, rename={"movement_type": "Movement type", "movements": "Movements", "units": "Units"},
                int_cols=["Movements", "Units"],
            )
            with st.container(border=True):
                st.markdown('<div class="section-title-sm">Movement summary</div>', unsafe_allow_html=True)
                ui.data_table(summary_table, summary_config, height=170)
            table, config = ui.prepare_table(
                view,
                columns=["movement_date", "movement_type", "product_name", "sku", "warehouse_name", "quantity", "reference", "notes"],
                rename={
                    "movement_date": "Date", "movement_type": "Type", "product_name": "Product", "sku": "SKU",
                    "warehouse_name": "Warehouse", "quantity": "Quantity", "reference": "Reference", "notes": "Notes",
                },
                int_cols=["Quantity"], date_cols=["Date"],
            )
            ui.data_table(table, config, height=420, key="inv_movements_table", empty_message="No stock movements match the filters")
