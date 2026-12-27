"""Sales and inventory analytics tools (validated, read-only)."""
from __future__ import annotations

from typing import Any

import pandas as pd

from src import analytics as an
from src.formatting import money, number, pct
from src.query_engine import (
    ToolResult,
    _bar_chart,
    _clamp_int,
    _line_chart,
    _parse_date,
    _pie_chart,
    _records,
)
from src.tools_base import (
    _apply_sales_filters,
    _filter_inventory,
    _filter_text,
    _growth_sentence,
    _period,
)


class SalesInventoryTools:
    # ------------------------------------------------------------------ sales
    def sales_summary(self, start_date: Any = None, end_date: Any = None, region: str | None = None,
                      category: str | None = None, product: str | None = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        bi = self._bi(start, end)
        sales = _apply_sales_filters(bi.sales_all, region, category, product)
        kpi = an.kpi_sales(sales, start, end, reference_date=bi.reference_date())
        period = _period(start, end)
        filters = _filter_text(region=region, category=category, product=product)
        monthly = an.monthly_sales(an.filter_by_date(sales, "order_date", start, end), months=12)

        lines = [f"**Sales performance** for {period}{filters}:", ""]
        lines.append(f"- **Total revenue:** {money(kpi['revenue'])} across **{number(kpi['orders'])}** orders ({number(kpi['units'])} units sold)")
        lines.append(f"- **Average order value:** {money(kpi['aov'])}")
        lines.append(f"- **Gross profit:** {money(kpi['gross_profit'])} ({pct(kpi['gross_margin_pct'])} gross margin)")
        lines.append(f"- **Growth:** {_growth_sentence(kpi['growth_pct'], kpi['revenue_latest_12m'], kpi['revenue_previous_12m'])}")
        if kpi["best_product"]:
            lines.append(f"- **Top product:** {kpi['best_product']} ({money(kpi['best_product_revenue'])})")
        if kpi["best_region"]:
            lines.append(f"- **Top region:** {kpi['best_region']} ({money(kpi['best_region_revenue'])})")
        if kpi["revenue"] == 0:
            lines.extend(["", "No sales records match this scope. Try a wider date range or remove a filter."])
        narrative = "\n".join(lines)

        table = monthly[["month", "revenue", "orders", "units", "gross_profit"]] if not monthly.empty else None
        chart = _line_chart(monthly["month"], monthly["revenue"], "Revenue", "Month", "Revenue (USD)") if not monthly.empty else None
        return ToolResult(
            tool="sales_summary", title="Sales performance", narrative=narrative,
            summary={**kpi, "period": period}, table=table,
            table_title="Monthly sales (latest 12 months)", chart=chart,
            sources=["sales_orders", "sales_order_items", "products", "customers"],
            follow_ups=["Show monthly sales growth.", "Which product generates the highest revenue?", "Compare sales between regions."],
        )

    def top_products(self, limit: int = 5, metric: str = "revenue", start_date: Any = None,
                     end_date: Any = None, region: str | None = None, category: str | None = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        limit = _clamp_int(limit, 1, 20, 5)
        metric = "units" if str(metric).lower() in ("units", "quantity", "volume") else "revenue"
        bi = self._bi(start, end)
        sales = _apply_sales_filters(bi.sales, region, category)
        products = an.sales_by_product(sales, top=limit, metric=metric)
        period = _period(start, end)
        filters = _filter_text(region=region, category=category)
        if products.empty:
            return ToolResult(
                tool="top_products", title="Top products",
                narrative=f"No product sales were recorded for {period}{filters}. Try a different period or remove a filter.",
                summary={"products": [], "period": period}, table=None,
                sources=["sales_orders", "sales_order_items", "products"],
                follow_ups=["What are the total sales?", "Compare sales between regions."],
            )
        top = products.iloc[0]
        if metric == "revenue":
            lead = (
                f"**{top['product_name']}** generated the highest revenue: **{money(top['revenue'])}** from "
                f"{number(top['units'])} units ({pct(top['revenue_share_pct'])} of total revenue, {pct(top['margin_pct'])} gross margin)."
            )
        else:
            lead = f"**{top['product_name']}** sold the most units: **{number(top['units'])}** units, generating {money(top['revenue'])} in revenue."
        lines = [lead, "", f"**Top {len(products)} products by {metric}** for {period}{filters}:", ""]
        for index, row in enumerate(products.itertuples(), start=1):
            lines.append(
                f"{index}. **{row.product_name}** ({row.category}) - {money(row.revenue)} revenue, {number(row.units)} units, "
                f"{pct(row.revenue_share_pct)} of revenue, {pct(row.margin_pct)} gross margin"
            )
        chart_metric = "units" if metric == "units" else "revenue"
        return ToolResult(
            tool="top_products", title=f"Top products by {metric}", narrative="\n".join(lines),
            summary={
                "metric": metric, "top_product": str(top["product_name"]),
                "top_value": float(top[chart_metric]), "products": _records(products, limit), "period": period,
            },
            table=products, table_title=f"Top {len(products)} products by {metric}",
            chart=_bar_chart(products[chart_metric], products["product_name"], "Units" if metric == "units" else "Revenue", "h", chart_metric.title(), "Product"),
            sources=["sales_orders", "sales_order_items", "products"],
            follow_ups=["What are the total sales?", "Which products have low stock?", "Show monthly sales growth."],
        )

    def sales_by_region(self, start_date: Any = None, end_date: Any = None, category: str | None = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        bi = self._bi(start, end)
        sales = _apply_sales_filters(bi.sales, None, category)
        regions = an.sales_by_region(sales)
        period = _period(start, end)
        filters = _filter_text(category=category)
        if regions.empty:
            return ToolResult(
                tool="sales_by_region", title="Sales by region",
                narrative=f"No regional sales were recorded for {period}{filters}.",
                summary={"regions": [], "period": period}, table=None,
                sources=["sales_orders", "sales_order_items"], follow_ups=["What are the total sales?"],
            )
        top = regions.iloc[0]
        lines = [
            f"**{top['region']}** leads regional sales with **{money(top['revenue'])}** ({pct(top['revenue_share_pct'])} of total revenue) across {number(top['orders'])} orders.",
            "", f"**Revenue by region** for {period}{filters}:", "",
        ]
        for row in regions.itertuples():
            lines.append(
                f"- **{row.region}:** {money(row.revenue)} ({pct(row.revenue_share_pct)} of revenue), {number(row.orders)} orders, "
                f"{number(row.customers)} customers, {pct(row.margin_pct)} gross margin"
            )
        if len(regions) > 1:
            gap = float(top["revenue"] - regions.iloc[1]["revenue"])
            lines.extend(["", f"The gap between {top['region']} and {regions.iloc[1]['region']} is {money(gap)}."])
        return ToolResult(
            tool="sales_by_region", title="Sales by region", narrative="\n".join(lines),
            summary={
                "top_region": str(top["region"]), "top_revenue": float(top["revenue"]),
                "regions": _records(regions), "period": period,
            },
            table=regions, table_title="Regional sales performance",
            chart=_pie_chart(regions["region"].tolist(), regions["revenue"].tolist(), "Revenue"),
            sources=["sales_orders", "sales_order_items", "customers"],
            follow_ups=["Which product generates the highest revenue?", "Show monthly sales growth."],
        )

    def monthly_sales_trend(self, months: int = 12, start_date: Any = None, end_date: Any = None,
                            region: str | None = None, category: str | None = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        months = _clamp_int(months, 1, 48, 12)
        bi = self._bi(start, end)
        sales = _apply_sales_filters(bi.sales, region, category)
        monthly = an.monthly_sales(sales, months=None if (start or end) else months)
        period = _period(start, end)
        filters = _filter_text(region=region, category=category)
        if monthly.empty:
            return ToolResult(
                tool="monthly_sales_trend", title="Monthly sales trend",
                narrative=f"No sales were recorded for {period}{filters}.",
                summary={"months": [], "period": period}, table=None,
                sources=["sales_orders", "sales_order_items"], follow_ups=["What are the total sales?"],
            )
        first, last = monthly.iloc[0], monthly.iloc[-1]
        change = (
            (float(last["revenue"]) - float(first["revenue"])) / float(first["revenue"]) * 100.0
            if float(first["revenue"]) > 0 else None
        )
        peak = monthly.loc[monthly["revenue"].idxmax()]
        trough = monthly.loc[monthly["revenue"].idxmin()]
        avg_revenue = float(monthly["revenue"].mean())
        total_revenue = float(monthly["revenue"].sum())
        change_text = f"a change of {change:+.1f}%" if change is not None else "no comparable starting value"
        lines = [
            f"Monthly revenue for {period}{filters} moved from **{money(first['revenue'])}** in {first['month']} to "
            f"**{money(last['revenue'])}** in {last['month']} ({change_text}).",
            "",
            f"- **Peak month:** {peak['month']} with {money(peak['revenue'])} ({number(peak['orders'])} orders)",
            f"- **Weakest month:** {trough['month']} with {money(trough['revenue'])}",
            f"- **Average monthly revenue:** {money(avg_revenue)}",
            f"- **Total for the window:** {money(total_revenue)} across {number(monthly['orders'].sum())} orders",
            f"- **Average gross margin:** {pct(monthly['gross_profit'].sum() / total_revenue * 100.0 if total_revenue else None)}",
        ]
        return ToolResult(
            tool="monthly_sales_trend", title="Monthly sales trend", narrative="\n".join(lines),
            summary={
                "first_month": str(first["month"]), "first_revenue": float(first["revenue"]),
                "last_month": str(last["month"]), "last_revenue": float(last["revenue"]),
                "change_pct": round(change, 2) if change is not None else None,
                "peak_month": str(peak["month"]), "peak_revenue": float(peak["revenue"]),
                "avg_monthly_revenue": round(avg_revenue, 2), "period": period,
                "months": _records(monthly),
            },
            table=monthly[["month", "revenue", "orders", "units", "gross_profit"]],
            table_title="Monthly sales",
            chart=_line_chart(monthly["month"], monthly["revenue"], "Revenue", "Month", "Revenue (USD)"),
            sources=["sales_orders", "sales_order_items", "products"],
            follow_ups=["Compare sales between regions.", "What are the total sales?", "Give me a complete business performance analysis."],
        )

    def top_customers(self, limit: int = 5, start_date: Any = None, end_date: Any = None, region: str | None = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        limit = _clamp_int(limit, 1, 20, 5)
        bi = self._bi(start, end)
        sales = _apply_sales_filters(bi.sales, region)
        customers = an.top_customers(sales, top=limit)
        period = _period(start, end)
        filters = _filter_text(region=region)
        if customers.empty:
            return ToolResult(
                tool="top_customers", title="Top customers",
                narrative=f"No customer sales were recorded for {period}{filters}.",
                summary={"customers": [], "period": period}, table=None,
                sources=["sales_orders", "sales_order_items", "customers"], follow_ups=["What are the total sales?"],
            )
        top = customers.iloc[0]
        lines = [
            f"**{top['customer_name']}** is the largest customer with **{money(top['revenue'])}** in revenue "
            f"({pct(top['revenue_share_pct'])} of total revenue) across {number(top['orders'])} orders, "
            f"an average order value of {money(top['aov'])}.",
            "", f"**Top {len(customers)} customers** for {period}{filters}:", "",
        ]
        for index, row in enumerate(customers.itertuples(), start=1):
            lines.append(
                f"{index}. **{row.customer_name}** ({row.region}, {row.industry}) - {money(row.revenue)} "
                f"({pct(row.revenue_share_pct)}), {number(row.orders)} orders, AOV {money(row.aov)}"
            )
        return ToolResult(
            tool="top_customers", title="Top customers", narrative="\n".join(lines),
            summary={
                "top_customer": str(top["customer_name"]), "top_revenue": float(top["revenue"]),
                "customers": _records(customers), "period": period,
            },
            table=customers, table_title=f"Top {len(customers)} customers by revenue",
            chart=_bar_chart(customers["revenue"], customers["customer_name"], "Revenue", "h", "Revenue", "Customer"),
            sources=["sales_orders", "sales_order_items", "customers"],
            follow_ups=["Which product generates the highest revenue?", "Show outstanding payments."],
        )

    # -------------------------------------------------------------- inventory
    def inventory_summary(self, category: str | None = None) -> ToolResult:
        bi = self._bi()
        inventory = _filter_inventory(bi.inventory, category)
        kpi = an.kpi_inventory(inventory, annual_cogs=bi._annual_cogs())
        by_warehouse = an.inventory_by_warehouse(inventory)
        filters = _filter_text(category=category)
        lines = [f"**Inventory position** (current snapshot){filters}:", ""]
        lines.append(f"- **Stock on hand:** {number(kpi['total_units'])} units across {number(kpi['total_skus'])} SKUs in {number(kpi['locations'])} warehouses")
        lines.append(f"- **Inventory value:** {money(kpi['inventory_value'])} at cost ({money(kpi['retail_value'])} at retail, {money(kpi['potential_margin'])} potential margin)")
        lines.append(f"- **Low stock:** {kpi['low_stock_rows']} warehouse record(s) across {kpi['low_stock_products']} product(s) at or below reorder level")
        lines.append(f"- **Out of stock:** {kpi['out_of_stock_rows']} record(s) across {kpi['out_of_stock_products']} product(s)")
        if kpi["stock_turnover"] is not None:
            lines.append(f"- **Stock turnover:** {kpi['stock_turnover']:.2f}x (annual cost of goods sold divided by inventory value)")
        else:
            lines.append("- **Stock turnover:** not available (no annual cost of goods sold or inventory value)")
        if not inventory.empty:
            low_names = sorted(inventory.loc[inventory["stock_status"] == "Low Stock", "product_name"].unique().tolist())
            out_names = sorted(inventory.loc[inventory["stock_status"] == "Out of Stock", "product_name"].unique().tolist())
            if low_names:
                lines.extend(["", f"Low-stock products: {', '.join(low_names[:8])}{' and others' if len(low_names) > 8 else ''}."])
            if out_names:
                lines.append(f"Out-of-stock products: {', '.join(out_names[:8])}{' and others' if len(out_names) > 8 else ''}.")
        if kpi["inventory_value"] == 0 and kpi["total_units"] == 0:
            lines.extend(["", "No inventory records match this filter."])
        return ToolResult(
            tool="inventory_summary", title="Inventory summary", narrative="\n".join(lines),
            summary={**kpi, "category": category},
            table=by_warehouse, table_title="Inventory by warehouse",
            chart=_bar_chart(by_warehouse["stock_value"], by_warehouse["warehouse_name"], "Inventory value", "h", "Stock value (USD)", "Warehouse") if not by_warehouse.empty else None,
            sources=["inventory", "products", "warehouses", "sales_order_items"],
            follow_ups=["Which products have low stock?", "Which products need restocking?", "What is the total inventory value?"],
        )

    def low_stock_products(self, limit: int = 10, category: str | None = None) -> ToolResult:
        limit = _clamp_int(limit, 1, 20, 10)
        bi = self._bi()
        inventory = _filter_inventory(bi.inventory, category)
        alerts = an.stock_alerts(inventory)
        low = alerts[alerts["priority"] == "High"].head(limit)
        filters = _filter_text(category=category)
        if low.empty:
            return ToolResult(
                tool="low_stock_products", title="Low-stock products",
                narrative=f"No products are currently at or below their reorder level{filters}.",
                summary={"low_stock_records": 0, "products": []}, table=None,
                sources=["inventory", "products", "warehouses"],
                follow_ups=["Which products are out of stock?", "What is the total inventory value?"],
            )
        product_count = int(low["product_name"].nunique())
        lines = [
            f"**{len(low)} low-stock record(s)** across **{product_count} product(s)** are at or below their reorder level{filters}:",
            "",
        ]
        for row in low.itertuples():
            lines.append(
                f"- **{row.product_name}** at {row.warehouse_name}: {number(row.quantity_on_hand)} units on hand vs reorder level "
                f"{number(row.reorder_level)} - suggested order {number(row.suggested_order_qty)} units (estimated {money(row.estimated_order_cost)})"
            )
        return ToolResult(
            tool="low_stock_products", title="Low-stock products", narrative="\n".join(lines),
            summary={
                "low_stock_records": int(len(low)), "products": product_count,
                "estimated_order_cost": round(float(low["estimated_order_cost"].sum()), 2), "rows": _records(low),
            },
            table=low, table_title="Low-stock products and reorder suggestions",
            chart=None, sources=["inventory", "products", "warehouses"],
            follow_ups=["Which products are out of stock?", "Which products need restocking?"],
        )

    def out_of_stock_products(self, limit: int = 10, category: str | None = None) -> ToolResult:
        limit = _clamp_int(limit, 1, 20, 10)
        bi = self._bi()
        inventory = _filter_inventory(bi.inventory, category)
        alerts = an.stock_alerts(inventory)
        out = alerts[alerts["priority"] == "Critical"].head(limit)
        filters = _filter_text(category=category)
        if out.empty:
            return ToolResult(
                tool="out_of_stock_products", title="Out-of-stock products",
                narrative=f"No products are currently out of stock{filters}.",
                summary={"out_of_stock_records": 0, "products": []}, table=None,
                sources=["inventory", "products", "warehouses"],
                follow_ups=["Which products have low stock?", "What is the total inventory value?"],
            )
        lines = [f"**{len(out)} product(s) are out of stock** at their primary warehouse{filters}:", ""]
        for row in out.itertuples():
            lines.append(
                f"- **{row.product_name}** ({row.sku}) at {row.warehouse_name}: 0 units on hand vs reorder level "
                f"{number(row.reorder_level)} - suggested order {number(row.suggested_order_qty)} units (estimated {money(row.estimated_order_cost)})"
            )
        return ToolResult(
            tool="out_of_stock_products", title="Out-of-stock products", narrative="\n".join(lines),
            summary={
                "out_of_stock_records": int(len(out)), "products": int(out["product_name"].nunique()),
                "estimated_order_cost": round(float(out["estimated_order_cost"].sum()), 2), "rows": _records(out),
            },
            table=out, table_title="Out-of-stock products and replenishment estimates",
            chart=None, sources=["inventory", "products", "warehouses"],
            follow_ups=["Which products have low stock?", "Which products need restocking?"],
        )

    def restock_recommendations(self, limit: int = 10, category: str | None = None) -> ToolResult:
        limit = _clamp_int(limit, 1, 20, 10)
        bi = self._bi()
        inventory = _filter_inventory(bi.inventory, category)
        alerts = an.stock_alerts(inventory)
        filters = _filter_text(category=category)
        if alerts.empty:
            return ToolResult(
                tool="restock_recommendations", title="Restock recommendations",
                narrative=f"All products are currently above their reorder levels{filters}. No replenishment is required.",
                summary={"records": 0, "estimated_order_cost": 0.0}, table=None,
                sources=["inventory", "products", "warehouses"],
                follow_ups=["What is the total inventory value?"],
            )
        top = alerts.head(limit)
        critical = int((alerts["priority"] == "Critical").sum())
        high = int((alerts["priority"] == "High").sum())
        total_cost = float(alerts["estimated_order_cost"].sum())
        lines = [
            f"**{len(alerts)} record(s) need replenishment** ({critical} out of stock, {high} at or below reorder level){filters}. "
            f"Estimated total replenishment cost: **{money(total_cost)}**.",
            "",
        ]
        for row in top.itertuples():
            lines.append(
                f"- **[{row.priority}] {row.product_name}** at {row.warehouse_name}: {number(row.quantity_on_hand)} on hand vs reorder "
                f"{number(row.reorder_level)} - order {number(row.suggested_order_qty)} units (estimated {money(row.estimated_order_cost)})"
            )
        if len(alerts) > len(top):
            lines.extend(["", f"Showing the {len(top)} most urgent of {len(alerts)} records."])
        return ToolResult(
            tool="restock_recommendations", title="Restock recommendations", narrative="\n".join(lines),
            summary={
                "records": int(len(alerts)), "critical": critical, "high": high,
                "estimated_order_cost": round(total_cost, 2), "rows": _records(alerts, limit),
            },
            table=alerts.head(limit), table_title="Restock recommendations",
            chart=None, sources=["inventory", "products", "warehouses"],
            follow_ups=["Which products are out of stock?", "Which products have low stock?", "What is the total inventory value?"],
        )
