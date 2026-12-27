"""Reusable analytical functions for the ERP domains.

Every number is calculated from actual database records (loaded by
``database.queries``) using pandas. Functions return plain dictionaries or
DataFrames so they can be reused by the dashboards, the BI engine, the AI
assistant tools, the recommendation engine and the test-suite.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Any

import numpy as np
import pandas as pd

CANCELLED = "Cancelled"
VALID_SALES_STATUSES = ("Completed", "Shipped", "Pending")


# ---------------------------------------------------------------------------
# Small helpers
# ---------------------------------------------------------------------------
def _empty(df: pd.DataFrame | None) -> bool:
    return df is None or len(df) == 0


def _round(value: Any, digits: int = 2) -> float | None:
    if value is None:
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    if np.isnan(number) or np.isinf(number):
        return None
    return round(number, digits)


def _pct(numerator: float, denominator: float, digits: int = 2) -> float | None:
    if not denominator:
        return None
    return round(numerator / denominator * 100.0, digits)


def filter_by_date(df: pd.DataFrame | None, column: str, start: Any = None, end: Any = None) -> pd.DataFrame:
    if _empty(df) or column not in df.columns:
        return df if df is not None else pd.DataFrame()
    out = df
    if start is not None:
        out = out[out[column] >= pd.Timestamp(start)]
    if end is not None:
        out = out[out[column] <= pd.Timestamp(end)]
    return out


def valid_sales(sales_df: pd.DataFrame | None) -> pd.DataFrame:
    """Return sales lines excluding cancelled orders."""
    if _empty(sales_df):
        return pd.DataFrame(columns=[
            "order_id", "order_number", "order_date", "status", "region", "customer_id",
            "customer_name", "industry", "product_id", "product_name", "category", "quantity",
            "unit_price", "discount_pct", "line_total", "unit_cost", "cogs",
        ])
    return sales_df[sales_df["status"].astype(str) != CANCELLED].copy()


def _month_key(series: pd.Series) -> pd.Series:
    return series.dt.strftime("%Y-%m")


def _month_start(month_keys: pd.Series) -> pd.Series:
    return pd.to_datetime(month_keys + "-01")


def _ensure(df: pd.DataFrame, columns: list[str]) -> pd.DataFrame:
    for column in columns:
        if column not in df.columns:
            df[column] = pd.Series(dtype="float64")
    return df


# ---------------------------------------------------------------------------
# SALES
# ---------------------------------------------------------------------------
def _growth_12m(valid: pd.DataFrame, reference: Any) -> tuple[float | None, float, float]:
    if _empty(valid) or "order_date" not in valid.columns:
        return None, 0.0, 0.0
    ref = pd.Timestamp(reference)
    dates = valid["order_date"]
    latest_start = ref - pd.Timedelta(days=365)
    previous_start = ref - pd.Timedelta(days=730)
    latest = float(valid.loc[(dates > latest_start) & (dates <= ref), "line_total"].sum())
    previous = float(valid.loc[(dates > previous_start) & (dates <= latest_start), "line_total"].sum())
    growth = round((latest - previous) / previous * 100.0, 2) if previous > 0 else None
    return growth, round(latest, 2), round(previous, 2)


def kpi_sales(
    sales_df: pd.DataFrame | None,
    start: Any = None,
    end: Any = None,
    reference_date: Any = None,
) -> dict[str, Any]:
    filtered = filter_by_date(sales_df, "order_date", start, end)
    valid = valid_sales(filtered)
    all_valid = valid_sales(sales_df)

    revenue = float(valid["line_total"].sum()) if not _empty(valid) else 0.0
    cogs = float(valid["cogs"].sum()) if not _empty(valid) else 0.0
    orders = int(valid["order_id"].nunique()) if not _empty(valid) else 0
    units = int(valid["quantity"].sum()) if not _empty(valid) else 0
    gross_profit = revenue - cogs

    if reference_date is None:
        reference_date = sales_df["order_date"].max() if not _empty(sales_df) and "order_date" in sales_df.columns else date.today()
    growth, latest_12m, previous_12m = _growth_12m(all_valid, reference_date)

    best_product = best_product_revenue = None
    best_region = best_region_revenue = None
    if not _empty(valid):
        by_product = valid.groupby("product_name", as_index=False)["line_total"].sum().sort_values("line_total", ascending=False)
        best_product = str(by_product.iloc[0]["product_name"])
        best_product_revenue = round(float(by_product.iloc[0]["line_total"]), 2)
        by_region = valid.groupby("region", as_index=False)["line_total"].sum().sort_values("line_total", ascending=False)
        best_region = str(by_region.iloc[0]["region"])
        best_region_revenue = round(float(by_region.iloc[0]["line_total"]), 2)

    avg_discount = (
        round(float((valid["discount_pct"] * valid["line_total"]).sum() / revenue), 2)
        if revenue else 0.0
    )

    return {
        "revenue": round(revenue, 2),
        "orders": orders,
        "units": units,
        "aov": round(revenue / orders, 2) if orders else 0.0,
        "cogs": round(cogs, 2),
        "gross_profit": round(gross_profit, 2),
        "gross_margin_pct": _pct(gross_profit, revenue),
        "growth_pct": growth,
        "revenue_latest_12m": latest_12m,
        "revenue_previous_12m": previous_12m,
        "best_product": best_product,
        "best_product_revenue": best_product_revenue,
        "best_region": best_region,
        "best_region_revenue": best_region_revenue,
        "unique_products": int(valid["product_id"].nunique()) if not _empty(valid) else 0,
        "unique_customers": int(valid["customer_id"].nunique()) if not _empty(valid) else 0,
        "avg_discount_pct": avg_discount,
        "cancelled_orders": int(filtered[filtered["status"] == CANCELLED]["order_id"].nunique()) if not _empty(filtered) else 0,
    }


def sales_by_product(sales_df: pd.DataFrame | None, top: int = 10, metric: str = "revenue") -> pd.DataFrame:
    valid = valid_sales(sales_df)
    columns = ["product_name", "category", "revenue", "units", "orders", "cogs", "profit", "margin_pct", "revenue_share_pct"]
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    grouped = valid.groupby(["product_name", "category"], as_index=False).agg(
        revenue=("line_total", "sum"),
        units=("quantity", "sum"),
        orders=("order_id", "nunique"),
        cogs=("cogs", "sum"),
    )
    grouped["profit"] = (grouped["revenue"] - grouped["cogs"]).round(2)
    grouped["margin_pct"] = np.where(grouped["revenue"] > 0, grouped["profit"] / grouped["revenue"] * 100, 0.0)
    total = grouped["revenue"].sum()
    grouped["revenue_share_pct"] = np.where(total > 0, grouped["revenue"] / total * 100, 0.0)
    sort_column = "units" if metric == "units" else "revenue"
    grouped = grouped.sort_values(sort_column, ascending=False).head(top)
    for column in ("revenue", "cogs", "profit", "margin_pct", "revenue_share_pct"):
        grouped[column] = grouped[column].round(2)
    return grouped[columns].reset_index(drop=True)


def sales_by_region(sales_df: pd.DataFrame | None) -> pd.DataFrame:
    valid = valid_sales(sales_df)
    columns = ["region", "revenue", "orders", "units", "customers", "cogs", "profit", "margin_pct", "revenue_share_pct"]
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    grouped = valid.groupby("region", as_index=False).agg(
        revenue=("line_total", "sum"),
        orders=("order_id", "nunique"),
        units=("quantity", "sum"),
        customers=("customer_id", "nunique"),
        cogs=("cogs", "sum"),
    )
    grouped["profit"] = (grouped["revenue"] - grouped["cogs"]).round(2)
    grouped["margin_pct"] = np.where(grouped["revenue"] > 0, grouped["profit"] / grouped["revenue"] * 100, 0.0)
    total = grouped["revenue"].sum()
    grouped["revenue_share_pct"] = np.where(total > 0, grouped["revenue"] / total * 100, 0.0)
    grouped = grouped.sort_values("revenue", ascending=False)
    for column in ("revenue", "cogs", "profit", "margin_pct", "revenue_share_pct"):
        grouped[column] = grouped[column].round(2)
    return grouped[columns].reset_index(drop=True)


def sales_by_category(sales_df: pd.DataFrame | None) -> pd.DataFrame:
    valid = valid_sales(sales_df)
    columns = ["category", "revenue", "units", "orders", "cogs", "profit", "margin_pct", "revenue_share_pct"]
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    grouped = valid.groupby("category", as_index=False).agg(
        revenue=("line_total", "sum"),
        units=("quantity", "sum"),
        orders=("order_id", "nunique"),
        cogs=("cogs", "sum"),
    )
    grouped["profit"] = (grouped["revenue"] - grouped["cogs"]).round(2)
    grouped["margin_pct"] = np.where(grouped["revenue"] > 0, grouped["profit"] / grouped["revenue"] * 100, 0.0)
    total = grouped["revenue"].sum()
    grouped["revenue_share_pct"] = np.where(total > 0, grouped["revenue"] / total * 100, 0.0)
    grouped = grouped.sort_values("revenue", ascending=False)
    for column in ("revenue", "cogs", "profit", "margin_pct", "revenue_share_pct"):
        grouped[column] = grouped[column].round(2)
    return grouped[columns].reset_index(drop=True)


def top_customers(sales_df: pd.DataFrame | None, top: int = 10) -> pd.DataFrame:
    valid = valid_sales(sales_df)
    columns = ["customer_name", "region", "industry", "revenue", "orders", "units", "aov", "revenue_share_pct"]
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    grouped = valid.groupby(["customer_name", "region", "industry"], as_index=False).agg(
        revenue=("line_total", "sum"),
        orders=("order_id", "nunique"),
        units=("quantity", "sum"),
    )
    grouped["aov"] = (grouped["revenue"] / grouped["orders"]).round(2)
    total = grouped["revenue"].sum()
    grouped["revenue_share_pct"] = np.where(total > 0, grouped["revenue"] / total * 100, 0.0).round(2)
    grouped["revenue"] = grouped["revenue"].round(2)
    return grouped.sort_values("revenue", ascending=False).head(top)[columns].reset_index(drop=True)


def monthly_sales(sales_df: pd.DataFrame | None, months: int | None = None) -> pd.DataFrame:
    valid = valid_sales(sales_df)
    columns = ["month", "month_start", "revenue", "cogs", "gross_profit", "orders", "units", "gross_margin_pct"]
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    work = valid.copy()
    work["month"] = _month_key(work["order_date"])
    grouped = work.groupby("month", as_index=False).agg(
        revenue=("line_total", "sum"),
        cogs=("cogs", "sum"),
        orders=("order_id", "nunique"),
        units=("quantity", "sum"),
    )
    grouped["gross_profit"] = (grouped["revenue"] - grouped["cogs"]).round(2)
    grouped["gross_margin_pct"] = np.where(grouped["revenue"] > 0, grouped["gross_profit"] / grouped["revenue"] * 100, 0.0).round(2)
    for column in ("revenue", "cogs"):
        grouped[column] = grouped[column].round(2)
    grouped["month_start"] = _month_start(grouped["month"])
    grouped = grouped.sort_values("month")
    if months:
        grouped = grouped.tail(months)
    return grouped[columns].reset_index(drop=True)


def order_totals(sales_df: pd.DataFrame | None) -> pd.DataFrame:
    valid = valid_sales(sales_df)
    columns = ["order_id", "order_date", "order_total", "units", "lines"]
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    grouped = valid.groupby("order_id", as_index=False).agg(
        order_date=("order_date", "first"),
        order_total=("line_total", "sum"),
        units=("quantity", "sum"),
        lines=("item_id", "count"),
    )
    grouped["order_total"] = grouped["order_total"].round(2)
    return grouped[columns]


def sales_transactions(sales_df: pd.DataFrame | None) -> pd.DataFrame:
    """Order-level table for the sales page."""
    valid = valid_sales(sales_df)
    columns = ["order_number", "order_date", "customer_name", "region", "status", "items", "units", "order_total"]
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    grouped = valid.groupby(["order_number", "order_date", "customer_name", "region", "status"], as_index=False).agg(
        items=("item_id", "count"),
        units=("quantity", "sum"),
        order_total=("line_total", "sum"),
    )
    grouped["order_total"] = grouped["order_total"].round(2)
    return grouped.sort_values("order_date", ascending=False)[columns].reset_index(drop=True)


def monthly_expenses(expenses_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["month", "month_start", "opex"]
    if _empty(expenses_df):
        return pd.DataFrame(columns=columns)
    work = expenses_df.copy()
    work["month"] = _month_key(work["expense_date"])
    grouped = work.groupby("month", as_index=False).agg(opex=("amount", "sum"))
    grouped["opex"] = grouped["opex"].round(2)
    grouped["month_start"] = _month_start(grouped["month"])
    return grouped.sort_values("month")[columns].reset_index(drop=True)


def monthly_finance(sales_df: pd.DataFrame | None, expenses_df: pd.DataFrame | None, months: int | None = None) -> pd.DataFrame:
    columns = ["month", "month_start", "revenue", "cogs", "gross_profit", "opex", "net_profit", "gross_margin_pct", "net_margin_pct", "orders"]
    sales_monthly = monthly_sales(sales_df)
    expense_monthly = monthly_expenses(expenses_df)
    if _empty(sales_monthly) and _empty(expense_monthly):
        return pd.DataFrame(columns=columns)
    merged = pd.merge(
        sales_monthly[["month", "month_start", "revenue", "cogs", "gross_profit", "orders"]],
        expense_monthly[["month", "opex"]],
        on="month", how="outer",
    )
    merged = merged.sort_values("month").reset_index(drop=True)
    merged["month_start"] = _month_start(merged["month"])
    for column in ("revenue", "cogs", "gross_profit", "opex"):
        merged[column] = merged[column].fillna(0.0).round(2)
    merged["orders"] = merged["orders"].fillna(0).astype(int)
    merged["net_profit"] = (merged["gross_profit"] - merged["opex"]).round(2)
    merged["gross_margin_pct"] = np.where(merged["revenue"] > 0, merged["gross_profit"] / merged["revenue"] * 100, 0.0).round(2)
    merged["net_margin_pct"] = np.where(merged["revenue"] > 0, merged["net_profit"] / merged["revenue"] * 100, 0.0).round(2)
    if months:
        merged = merged.tail(months)
    return merged[columns].reset_index(drop=True)


# ---------------------------------------------------------------------------
# INVENTORY
# ---------------------------------------------------------------------------
def kpi_inventory(inventory_df: pd.DataFrame | None, annual_cogs: float | None = None) -> dict[str, Any]:
    if _empty(inventory_df):
        return {
            "total_units": 0, "total_skus": 0, "locations": 0, "inventory_value": 0.0,
            "retail_value": 0.0, "potential_margin": 0.0, "low_stock_rows": 0,
            "low_stock_products": 0, "out_of_stock_rows": 0, "out_of_stock_products": 0,
            "healthy_rows": 0, "stock_turnover": None, "stock_status_counts": {},
        }
    status = inventory_df["stock_status"]
    inventory_value = float(inventory_df["stock_value"].sum())
    retail_value = float(inventory_df["retail_value"].sum())
    return {
        "total_units": int(inventory_df["quantity_on_hand"].sum()),
        "total_skus": int(inventory_df["product_id"].nunique()),
        "locations": int(inventory_df["warehouse_id"].nunique()),
        "inventory_value": round(inventory_value, 2),
        "retail_value": round(retail_value, 2),
        "potential_margin": round(retail_value - inventory_value, 2),
        "low_stock_rows": int((status == "Low Stock").sum()),
        "low_stock_products": int(inventory_df.loc[status == "Low Stock", "product_id"].nunique()),
        "out_of_stock_rows": int((status == "Out of Stock").sum()),
        "out_of_stock_products": int(inventory_df.loc[status == "Out of Stock", "product_id"].nunique()),
        "healthy_rows": int((status == "Healthy").sum()),
        "stock_turnover": round(annual_cogs / inventory_value, 2) if annual_cogs and inventory_value else None,
        "stock_status_counts": status.value_counts().to_dict(),
    }


def inventory_by_warehouse(inventory_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["warehouse_name", "warehouse_city", "skus", "units", "stock_value", "retail_value", "low_stock_rows", "out_of_stock_rows"]
    if _empty(inventory_df):
        return pd.DataFrame(columns=columns)
    grouped = inventory_df.groupby(["warehouse_name", "warehouse_city"], as_index=False).agg(
        skus=("product_id", "nunique"),
        units=("quantity_on_hand", "sum"),
        stock_value=("stock_value", "sum"),
        retail_value=("retail_value", "sum"),
        low_stock_rows=("stock_status", lambda s: int((s == "Low Stock").sum())),
        out_of_stock_rows=("stock_status", lambda s: int((s == "Out of Stock").sum())),
    )
    grouped["stock_value"] = grouped["stock_value"].round(2)
    grouped["retail_value"] = grouped["retail_value"].round(2)
    return grouped.sort_values("stock_value", ascending=False)[columns].reset_index(drop=True)


def inventory_by_category(inventory_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["category", "skus", "units", "stock_value", "retail_value", "low_stock_rows", "out_of_stock_rows"]
    if _empty(inventory_df):
        return pd.DataFrame(columns=columns)
    grouped = inventory_df.groupby("category", as_index=False).agg(
        skus=("product_id", "nunique"),
        units=("quantity_on_hand", "sum"),
        stock_value=("stock_value", "sum"),
        retail_value=("retail_value", "sum"),
        low_stock_rows=("stock_status", lambda s: int((s == "Low Stock").sum())),
        out_of_stock_rows=("stock_status", lambda s: int((s == "Out of Stock").sum())),
    )
    grouped["stock_value"] = grouped["stock_value"].round(2)
    grouped["retail_value"] = grouped["retail_value"].round(2)
    return grouped.sort_values("stock_value", ascending=False)[columns].reset_index(drop=True)


def stock_alerts(inventory_df: pd.DataFrame | None) -> pd.DataFrame:
    """Low-stock and out-of-stock records with reorder suggestions."""
    columns = [
        "product_name", "sku", "category", "warehouse_name", "stock_status", "quantity_on_hand",
        "reorder_level", "max_stock_level", "shortage_units", "suggested_order_qty",
        "unit_cost", "estimated_order_cost", "priority",
    ]
    if _empty(inventory_df):
        return pd.DataFrame(columns=columns)
    alerts = inventory_df[inventory_df["stock_status"].isin(["Low Stock", "Out of Stock"])].copy()
    if alerts.empty:
        return pd.DataFrame(columns=columns)
    alerts["shortage_units"] = (alerts["reorder_level"] - alerts["quantity_on_hand"]).clip(lower=0).astype(int)
    target = np.maximum(alerts["reorder_level"] * 2, alerts["reorder_level"] + 5)
    alerts["suggested_order_qty"] = (target - alerts["quantity_on_hand"]).clip(lower=1).astype(int)
    alerts["estimated_order_cost"] = (alerts["suggested_order_qty"] * alerts["unit_cost"]).round(2)
    alerts["priority"] = np.where(alerts["stock_status"] == "Out of Stock", "Critical", "High")
    alerts["_sort"] = alerts["quantity_on_hand"] - alerts["reorder_level"]
    alerts = alerts.sort_values(["_sort", "estimated_order_cost"], ascending=[True, False])
    return alerts[columns].reset_index(drop=True)


def stock_movement_summary(movements_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["movement_type", "movements", "units"]
    if _empty(movements_df):
        return pd.DataFrame(columns=columns)
    grouped = movements_df.groupby("movement_type", as_index=False).agg(
        movements=("id", "count"), units=("quantity", "sum"),
    )
    grouped["units"] = grouped["units"].abs()
    return grouped.sort_values("movements", ascending=False)[columns].reset_index(drop=True)


# ---------------------------------------------------------------------------
# FINANCE
# ---------------------------------------------------------------------------
def kpi_finance(
    sales_df: pd.DataFrame | None,
    expenses_df: pd.DataFrame | None,
    invoices_df: pd.DataFrame | None,
    start: Any = None,
    end: Any = None,
) -> dict[str, Any]:
    sales_kpi = kpi_sales(sales_df, start, end)
    revenue = sales_kpi["revenue"]
    cogs = sales_kpi["cogs"]
    gross_profit = sales_kpi["gross_profit"]
    expenses_filtered = filter_by_date(expenses_df, "expense_date", start, end)
    opex = float(expenses_filtered["amount"].sum()) if not _empty(expenses_filtered) else 0.0
    total_expenses = cogs + opex
    net_profit = revenue - total_expenses

    invoice_count = int(len(invoices_df)) if not _empty(invoices_df) else 0
    total_invoiced = float(invoices_df["amount"].sum()) if invoice_count else 0.0
    collected = float(invoices_df["paid_amount"].sum()) if invoice_count else 0.0
    if invoice_count:
        open_invoices = invoices_df[invoices_df["balance"] > 0]
        outstanding = float(open_invoices["balance"].sum())
        overdue = invoices_df[invoices_df["is_overdue"] == True]  # noqa: E712
        overdue_amount = float(overdue["balance"].sum())
        overdue_count = int(len(overdue))
        unpaid_count = int((invoices_df["status"] == "Unpaid").sum())
        paid_count = int((invoices_df["status"] == "Paid").sum())
        partial_count = int((invoices_df["status"] == "Partially Paid").sum())
    else:
        outstanding = overdue_amount = 0.0
        overdue_count = unpaid_count = paid_count = partial_count = 0

    return {
        "revenue": round(revenue, 2),
        "cogs": round(cogs, 2),
        "gross_profit": round(gross_profit, 2),
        "gross_margin_pct": _pct(gross_profit, revenue),
        "opex": round(opex, 2),
        "total_expenses": round(total_expenses, 2),
        "net_profit": round(net_profit, 2),
        "net_margin_pct": _pct(net_profit, revenue),
        "opex_ratio_pct": _pct(opex, revenue),
        "total_invoiced": round(total_invoiced, 2),
        "collected": round(collected, 2),
        "collection_rate_pct": _pct(collected, total_invoiced),
        "outstanding": round(outstanding, 2),
        "overdue_amount": round(overdue_amount, 2),
        "overdue_count": overdue_count,
        "invoice_count": invoice_count,
        "paid_count": paid_count,
        "partial_count": partial_count,
        "unpaid_count": unpaid_count,
    }


def expense_breakdown(expenses_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["category", "amount", "transactions", "share_pct"]
    if _empty(expenses_df):
        return pd.DataFrame(columns=columns)
    grouped = expenses_df.groupby("category", as_index=False).agg(
        amount=("amount", "sum"), transactions=("id", "count"),
    )
    total = grouped["amount"].sum()
    grouped["share_pct"] = np.where(total > 0, grouped["amount"] / total * 100, 0.0)
    grouped["amount"] = grouped["amount"].round(2)
    grouped["share_pct"] = grouped["share_pct"].round(2)
    return grouped.sort_values("amount", ascending=False)[columns].reset_index(drop=True)


def payment_status_breakdown(invoices_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["status", "invoices", "amount", "paid_amount", "balance"]
    if _empty(invoices_df):
        return pd.DataFrame(columns=columns)
    grouped = invoices_df.groupby("status", as_index=False).agg(
        invoices=("id", "count"), amount=("amount", "sum"),
        paid_amount=("paid_amount", "sum"), balance=("balance", "sum"),
    )
    for column in ("amount", "paid_amount", "balance"):
        grouped[column] = grouped[column].round(2)
    return grouped.sort_values("balance", ascending=False)[columns].reset_index(drop=True)


def receivables_table(invoices_df: pd.DataFrame | None, top: int | None = None) -> pd.DataFrame:
    columns = [
        "invoice_number", "customer_name", "region", "invoice_date", "due_date", "amount",
        "paid_amount", "balance", "status", "days_overdue", "aging_bucket",
    ]
    if _empty(invoices_df):
        return pd.DataFrame(columns=columns)
    open_inv = invoices_df[invoices_df["balance"] > 0].copy()
    if open_inv.empty:
        return pd.DataFrame(columns=columns)
    open_inv["days_overdue"] = open_inv["days_overdue"].fillna(0).astype(int)

    def _bucket(days: int) -> str:
        if days <= 0:
            return "Current"
        if days <= 30:
            return "1-30 days"
        if days <= 60:
            return "31-60 days"
        if days <= 90:
            return "61-90 days"
        return "90+ days"

    open_inv["aging_bucket"] = open_inv["days_overdue"].map(_bucket)
    open_inv = open_inv.sort_values(["days_overdue", "balance"], ascending=[False, False])
    if top:
        open_inv = open_inv.head(top)
    return open_inv[columns].reset_index(drop=True)


def aging_summary(invoices_df: pd.DataFrame | None) -> pd.DataFrame:
    receivables = receivables_table(invoices_df)
    columns = ["aging_bucket", "invoices", "balance"]
    if _empty(receivables):
        return pd.DataFrame(columns=columns)
    grouped = receivables.groupby("aging_bucket", as_index=False).agg(
        invoices=("invoice_number", "count"), balance=("balance", "sum"),
    )
    order = ["Current", "1-30 days", "31-60 days", "61-90 days", "90+ days"]
    grouped["_order"] = grouped["aging_bucket"].map({name: i for i, name in enumerate(order)})
    grouped = grouped.sort_values("_order")
    grouped["balance"] = grouped["balance"].round(2)
    return grouped[columns].reset_index(drop=True)


# ---------------------------------------------------------------------------
# HUMAN RESOURCES
# ---------------------------------------------------------------------------
def _employed(employees_df: pd.DataFrame | None) -> pd.DataFrame:
    if _empty(employees_df):
        return pd.DataFrame(columns=["id", "full_name", "department_name", "salary", "status", "hire_date", "position"])
    return employees_df[employees_df["status"] != "Terminated"].copy()


def kpi_hr(
    employees_df: pd.DataFrame | None,
    attendance_df: pd.DataFrame | None,
    recruitment_df: pd.DataFrame | None = None,
    as_of: Any = None,
) -> dict[str, Any]:
    employed = _employed(employees_df)
    reference = pd.Timestamp(as_of or date.today())
    total_employees = int(len(employed))
    active_count = int((employees_df["status"] == "Active").sum()) if not _empty(employees_df) else 0
    on_leave = int((employees_df["status"] == "On Leave").sum()) if not _empty(employees_df) else 0
    terminated = int((employees_df["status"] == "Terminated").sum()) if not _empty(employees_df) else 0
    avg_salary = float(employed["salary"].mean()) if total_employees else 0.0
    median_salary = float(employed["salary"].median()) if total_employees else 0.0
    annual_payroll = float(employed["salary"].sum()) if total_employees else 0.0

    if not _empty(attendance_df):
        attended = attendance_df["status"].isin(["Present", "Remote"])
        attendance_rate = round(float(attended.mean()) * 100.0, 2)
        attendance_records = int(len(attendance_df))
        remote_share = round(float((attendance_df["status"] == "Remote").mean()) * 100.0, 2)
    else:
        attendance_rate = None
        attendance_records = 0
        remote_share = None

    new_hires_12m = 0
    if total_employees and "hire_date" in employed.columns:
        new_hires_12m = int((employed["hire_date"] >= reference - pd.Timedelta(days=365)).sum())

    open_positions = 0
    total_openings = 0
    if not _empty(recruitment_df):
        open_positions = int((recruitment_df["status"] == "Open").sum())
        total_openings = int(len(recruitment_df))

    return {
        "total_employees": total_employees,
        "active_employees": active_count,
        "on_leave": on_leave,
        "terminated": terminated,
        "departments": int(employed["department_name"].nunique()) if total_employees else 0,
        "avg_salary": round(avg_salary, 2),
        "median_salary": round(median_salary, 2),
        "annual_payroll": round(annual_payroll, 2),
        "monthly_payroll": round(annual_payroll / 12.0, 2),
        "attendance_rate": attendance_rate,
        "attendance_records": attendance_records,
        "remote_share_pct": remote_share,
        "new_hires_12m": new_hires_12m,
        "open_positions": open_positions,
        "total_openings": total_openings,
    }


def employees_by_department(employees_df: pd.DataFrame | None, attendance_df: pd.DataFrame | None = None) -> pd.DataFrame:
    columns = ["department_name", "headcount", "avg_salary", "total_salary", "min_salary", "max_salary", "attendance_rate_pct"]
    employed = _employed(employees_df)
    if _empty(employed):
        return pd.DataFrame(columns=columns)
    grouped = employed.groupby("department_name", as_index=False).agg(
        headcount=("id", "count"),
        avg_salary=("salary", "mean"),
        total_salary=("salary", "sum"),
        min_salary=("salary", "min"),
        max_salary=("salary", "max"),
    )
    grouped["attendance_rate_pct"] = np.nan
    if not _empty(attendance_df) and "department_name" in attendance_df.columns:
        attendance = attendance_df.copy()
        attendance["attended"] = attendance["status"].isin(["Present", "Remote"])
        rates = attendance.groupby("department_name", as_index=False)["attended"].mean()
        rates["attendance_rate_pct"] = (rates["attended"] * 100).round(2)
        grouped = grouped.merge(rates[["department_name", "attendance_rate_pct"]], on="department_name", how="left", suffixes=("", "_new"))
        grouped["attendance_rate_pct"] = grouped["attendance_rate_pct_new"].fillna(grouped["attendance_rate_pct"])
        grouped = grouped.drop(columns=["attendance_rate_pct_new"])
    for column in ("avg_salary", "total_salary", "min_salary", "max_salary"):
        grouped[column] = grouped[column].round(2)
    return grouped.sort_values("headcount", ascending=False)[columns].reset_index(drop=True)


def attendance_summary(attendance_df: pd.DataFrame | None) -> dict[str, Any]:
    if _empty(attendance_df):
        return {
            "records": 0, "rate_pct": None, "avg_hours": None, "remote_share_pct": None,
            "by_status": pd.DataFrame(columns=["status", "records", "share_pct"]),
            "by_department": pd.DataFrame(columns=["department_name", "records", "attendance_rate_pct", "avg_hours"]),
        }
    work = attendance_df.copy()
    work["attended"] = work["status"].isin(["Present", "Remote"])
    by_status = work.groupby("status", as_index=False).agg(records=("id", "count"))
    by_status["share_pct"] = (by_status["records"] / by_status["records"].sum() * 100).round(2)
    by_status = by_status.sort_values("records", ascending=False).reset_index(drop=True)
    by_department = work.groupby("department_name", as_index=False).agg(
        records=("id", "count"), attendance_rate_pct=("attended", lambda s: round(float(s.mean()) * 100, 2)),
        avg_hours=("hours_worked", "mean"),
    )
    by_department["avg_hours"] = by_department["avg_hours"].round(2)
    return {
        "records": int(len(work)),
        "rate_pct": round(float(work["attended"].mean()) * 100.0, 2),
        "avg_hours": round(float(work.loc[work["attended"], "hours_worked"].mean()), 2) if work["attended"].any() else None,
        "remote_share_pct": round(float((work["status"] == "Remote").mean()) * 100.0, 2),
        "by_status": by_status,
        "by_department": by_department.sort_values("attendance_rate_pct", ascending=False).reset_index(drop=True),
    }


def recruitment_summary(recruitment_df: pd.DataFrame | None) -> dict[str, Any]:
    if _empty(recruitment_df):
        return {
            "total": 0, "open": 0, "closed": 0, "on_hold": 0, "candidates": 0,
            "interviews": 0, "offers": 0, "hires": 0, "avg_time_to_close_days": None,
            "by_status": pd.DataFrame(columns=["status", "roles", "candidates", "hires"]),
            "by_department": pd.DataFrame(columns=["department_name", "roles", "open_roles", "candidates", "hires"]),
        }
    work = recruitment_df.copy()
    work["hired"] = work["hired_employee_id"].notna()
    closed = work[work["closed_date"].notna()].copy()
    avg_close = None
    if not closed.empty:
        avg_close = round(float((closed["closed_date"] - closed["opened_date"]).dt.days.mean()), 1)
    by_status = work.groupby("status", as_index=False).agg(
        roles=("id", "count"), candidates=("candidates_applied", "sum"), hires=("hired", "sum"),
    )
    by_status["hires"] = by_status["hires"].astype(int)
    by_department = work.groupby("department_name", as_index=False).agg(
        roles=("id", "count"),
        open_roles=("status", lambda s: int((s == "Open").sum())),
        candidates=("candidates_applied", "sum"),
        hires=("hired", "sum"),
    )
    by_department["hires"] = by_department["hires"].astype(int)
    return {
        "total": int(len(work)),
        "open": int((work["status"] == "Open").sum()),
        "closed": int((work["status"] == "Closed").sum()),
        "on_hold": int((work["status"] == "On Hold").sum()),
        "candidates": int(work["candidates_applied"].sum()),
        "interviews": int(work["interviews"].sum()),
        "offers": int(work["offers_made"].sum()),
        "hires": int(work["hired"].sum()),
        "avg_time_to_close_days": avg_close,
        "by_status": by_status.reset_index(drop=True),
        "by_department": by_department.sort_values("roles", ascending=False).reset_index(drop=True),
    }


# ---------------------------------------------------------------------------
# PROCUREMENT
# ---------------------------------------------------------------------------
def prepare_purchase_orders(po_df: pd.DataFrame | None, as_of: Any = None) -> pd.DataFrame:
    """Add derived delay and lead-time columns to purchase orders."""
    if _empty(po_df):
        return pd.DataFrame(columns=[
            "po_id", "po_number", "supplier_name", "order_date", "expected_delivery_date",
            "actual_delivery_date", "status", "total_amount", "is_delayed", "is_currently_delayed",
            "delay_days", "lead_time_days", "is_pending",
        ])
    work = po_df.copy()
    reference = pd.Timestamp(as_of or date.today())
    received = work["status"] == "Received"
    actual_late = work["actual_delivery_date"].notna() & (work["actual_delivery_date"] > work["expected_delivery_date"])
    work["is_delayed"] = ((work["status"] == "Delayed") | actual_late) & (work["status"] != CANCELLED)
    work["is_currently_delayed"] = (work["status"] == "Delayed") & (work["status"] != CANCELLED)
    delay_received = (work["actual_delivery_date"] - work["expected_delivery_date"]).dt.days
    delay_open = (reference - work["expected_delivery_date"]).dt.days
    work["delay_days"] = np.where(
        received & work["actual_delivery_date"].notna(),
        delay_received.clip(lower=0),
        np.where(work["status"] == "Delayed", delay_open.clip(lower=0), 0),
    )
    work["delay_days"] = work["delay_days"].fillna(0).astype(int)
    work["lead_time_days"] = np.where(received & work["actual_delivery_date"].notna(), (work["actual_delivery_date"] - work["order_date"]).dt.days, np.nan)
    work["is_pending"] = work["status"].isin(["Pending", "Approved"])
    return work


def kpi_procurement(po_df: pd.DataFrame | None, as_of: Any = None) -> dict[str, Any]:
    work = prepare_purchase_orders(po_df, as_of)
    if _empty(work):
        return {
            "total_purchase_value": 0.0, "po_count": 0, "received_count": 0, "pending_count": 0,
            "delayed_count": 0, "late_received_count": 0, "cancelled_count": 0, "on_time_rate_pct": None,
            "avg_lead_time_days": None, "pending_value": 0.0, "delayed_value": 0.0,
            "open_value": 0.0, "avg_po_value": 0.0, "supplier_count": 0,
        }
    valid = work[work["status"] != CANCELLED]
    received = valid[valid["status"] == "Received"]
    on_time_received = received[received["is_delayed"] == False]  # noqa: E712
    pending = valid[valid["is_pending"]]
    delayed = valid[valid["is_currently_delayed"] == True]  # noqa: E712
    late_received = received[received["is_delayed"] == True]  # noqa: E712
    total_value = float(valid["total_amount"].sum())
    return {
        "total_purchase_value": round(total_value, 2),
        "po_count": int(len(valid)),
        "received_count": int(len(received)),
        "pending_count": int(len(pending)),
        "delayed_count": int(len(delayed)),
        "late_received_count": int(len(late_received)),
        "cancelled_count": int((work["status"] == CANCELLED).sum()),
        "on_time_rate_pct": round(float(len(on_time_received) / len(received) * 100.0), 2) if len(received) else None,
        "avg_lead_time_days": round(float(received["lead_time_days"].mean()), 1) if len(received) and received["lead_time_days"].notna().any() else None,
        "pending_value": round(float(pending["total_amount"].sum()), 2),
        "delayed_value": round(float(delayed["total_amount"].sum()), 2),
        "open_value": round(float(pending["total_amount"].sum() + delayed["total_amount"].sum()), 2),
        "avg_po_value": round(total_value / len(valid), 2) if len(valid) else 0.0,
        "supplier_count": int(valid["supplier_id"].nunique()),
    }


def supplier_performance(po_df: pd.DataFrame | None, suppliers_df: pd.DataFrame | None, as_of: Any = None) -> pd.DataFrame:
    columns = [
        "supplier_name", "category", "country", "rating", "po_count", "total_spend", "spend_share_pct",
        "received_count", "delayed_orders", "on_time_rate_pct", "avg_delay_days", "avg_lead_time_days",
        "performance_score", "grade",
    ]
    if _empty(suppliers_df):
        return pd.DataFrame(columns=columns)
    work = prepare_purchase_orders(po_df, as_of)
    base = suppliers_df[["id", "name", "category", "country", "rating"]].rename(columns={"id": "supplier_id", "name": "supplier_name"})
    if _empty(work):
        base = base.assign(
            po_count=0, total_spend=0.0, received_count=0, delayed_orders=0, on_time_rate_pct=np.nan,
            avg_delay_days=np.nan, avg_lead_time_days=np.nan,
        )
    else:
        valid = work[work["status"] != CANCELLED].copy()
        valid["on_time"] = (valid["status"] == "Received") & (~valid["is_delayed"])
        valid["late_received_delay"] = np.where(
            (valid["status"] == "Received") & (valid["is_delayed"]),
            valid["delay_days"], np.nan,
        )
        grouped = valid.groupby("supplier_id", as_index=False).agg(
            po_count=("po_id", "count"),
            total_spend=("total_amount", "sum"),
            received_count=("status", lambda s: int((s == "Received").sum())),
            on_time_count=("on_time", "sum"),
            delayed_orders=("is_delayed", "sum"),
            avg_delay_days=("late_received_delay", "mean"),
            avg_lead_time_days=("lead_time_days", "mean"),
        )
        grouped["on_time_rate_pct"] = np.where(grouped["received_count"] > 0, grouped["on_time_count"] / grouped["received_count"] * 100.0, np.nan)
        base = base.merge(grouped, on="supplier_id", how="left")
        for column in ("po_count", "received_count", "delayed_orders"):
            base[column] = base[column].fillna(0).astype(int)
        for column in ("total_spend", "avg_delay_days", "avg_lead_time_days", "on_time_rate_pct"):
            base[column] = base[column].astype(float)

    total_spend = base["total_spend"].sum()
    base["spend_share_pct"] = np.where(total_spend > 0, base["total_spend"] / total_spend * 100.0, 0.0)
    rating_score = base["rating"] / 5.0 * 100.0
    has_receipts = base["received_count"] > 0
    base["performance_score"] = np.where(
        has_receipts,
        0.6 * rating_score + 0.4 * base["on_time_rate_pct"].fillna(0.0),
        rating_score,
    )
    base["grade"] = np.select(
        [base["performance_score"] >= 85, base["performance_score"] >= 70, base["performance_score"] >= 55],
        ["A", "B", "C"], default="D",
    )
    for column in ("total_spend", "spend_share_pct", "on_time_rate_pct", "avg_delay_days", "avg_lead_time_days", "performance_score"):
        base[column] = base[column].round(2)
    return base.sort_values(["performance_score", "total_spend"], ascending=False)[columns].reset_index(drop=True)


def delayed_purchase_orders(po_df: pd.DataFrame | None, as_of: Any = None) -> pd.DataFrame:
    columns = ["po_number", "supplier_name", "order_date", "expected_delivery_date", "status", "total_amount", "delay_days"]
    work = prepare_purchase_orders(po_df, as_of)
    if _empty(work):
        return pd.DataFrame(columns=columns)
    delayed = work[work["is_currently_delayed"] == True].sort_values("delay_days", ascending=False)  # noqa: E712
    return delayed[columns].reset_index(drop=True)


def po_status_breakdown(po_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["status", "orders", "amount"]
    if _empty(po_df):
        return pd.DataFrame(columns=columns)
    grouped = po_df.groupby("status", as_index=False).agg(orders=("po_id", "count"), amount=("total_amount", "sum"))
    grouped["amount"] = grouped["amount"].round(2)
    return grouped.sort_values("orders", ascending=False)[columns].reset_index(drop=True)


def monthly_procurement(po_df: pd.DataFrame | None) -> pd.DataFrame:
    columns = ["month", "month_start", "spend", "orders"]
    if _empty(po_df):
        return pd.DataFrame(columns=columns)
    valid = po_df[po_df["status"] != CANCELLED].copy()
    if valid.empty:
        return pd.DataFrame(columns=columns)
    valid["month"] = _month_key(valid["order_date"])
    grouped = valid.groupby("month", as_index=False).agg(spend=("total_amount", "sum"), orders=("po_id", "count"))
    grouped["spend"] = grouped["spend"].round(2)
    grouped["month_start"] = _month_start(grouped["month"])
    return grouped.sort_values("month")[columns].reset_index(drop=True)


# ---------------------------------------------------------------------------
# CROSS-DOMAIN HELPERS
# ---------------------------------------------------------------------------
def expense_anomalies(expenses_df: pd.DataFrame | None, threshold: float = 1.5) -> pd.DataFrame:
    """Monthly expense categories whose latest value is far above their 3-month average."""
    columns = ["category", "month", "amount", "trailing_avg", "ratio", "description"]
    if _empty(expenses_df):
        return pd.DataFrame(columns=columns)
    work = expenses_df.copy()
    work["month"] = _month_key(work["expense_date"])
    monthly = work.groupby(["category", "month"], as_index=False).agg(amount=("amount", "sum"), description=("description", "first"))
    monthly = monthly.sort_values(["category", "month"]).reset_index(drop=True)
    rows: list[dict[str, Any]] = []
    for category, group in monthly.groupby("category"):
        group = group.sort_values("month").reset_index(drop=True)
        if len(group) < 4:
            continue
        for i in range(3, len(group)):
            trailing = group.loc[i - 3:i - 1, "amount"].mean()
            amount = group.loc[i, "amount"]
            if trailing > 0 and amount / trailing >= threshold:
                rows.append({
                    "category": category, "month": group.loc[i, "month"], "amount": round(float(amount), 2),
                    "trailing_avg": round(float(trailing), 2), "ratio": round(float(amount / trailing), 2),
                    "description": group.loc[i, "description"],
                })
    if not rows:
        return pd.DataFrame(columns=columns)
    return pd.DataFrame(rows).sort_values("ratio", ascending=False).reset_index(drop=True)


def declining_products(sales_df: pd.DataFrame | None, months: int = 3, drop_threshold: float = -20.0, min_revenue: float = 5000.0) -> pd.DataFrame:
    """Products whose latest ``months`` revenue fell by more than ``drop_threshold`` % versus the prior period."""
    columns = ["product_name", "category", "recent_revenue", "previous_revenue", "change_pct", "recent_units", "previous_units"]
    valid = valid_sales(sales_df)
    if _empty(valid):
        return pd.DataFrame(columns=columns)
    max_date = valid["order_date"].max()
    recent_start = max_date - pd.DateOffset(months=months)
    previous_start = recent_start - pd.DateOffset(months=months)
    recent = valid[(valid["order_date"] > recent_start) & (valid["order_date"] <= max_date)]
    previous = valid[(valid["order_date"] > previous_start) & (valid["order_date"] <= recent_start)]
    if recent.empty or previous.empty:
        return pd.DataFrame(columns=columns)
    rec = recent.groupby(["product_name", "category"], as_index=False).agg(recent_revenue=("line_total", "sum"), recent_units=("quantity", "sum"))
    prev = previous.groupby(["product_name", "category"], as_index=False).agg(previous_revenue=("line_total", "sum"), previous_units=("quantity", "sum"))
    merged = rec.merge(prev, on=["product_name", "category"], how="inner")
    merged["change_pct"] = ((merged["recent_revenue"] - merged["previous_revenue"]) / merged["previous_revenue"] * 100).round(2)
    merged = merged[(merged["change_pct"] <= drop_threshold) & (merged["previous_revenue"] >= min_revenue)]
    for column in ("recent_revenue", "previous_revenue"):
        merged[column] = merged[column].round(2)
    return merged.sort_values("change_pct")[columns].reset_index(drop=True)


def product_profitability(sales_df: pd.DataFrame | None, min_revenue: float = 5000.0, margin_threshold: float = 20.0) -> pd.DataFrame:
    columns = ["product_name", "category", "revenue", "profit", "margin_pct", "units"]
    products = sales_by_product(sales_df, top=1000)
    if products.empty:
        return pd.DataFrame(columns=columns)
    low = products[(products["revenue"] >= min_revenue) & (products["margin_pct"] < margin_threshold)]
    return low.sort_values("margin_pct")[columns].reset_index(drop=True)


def slow_moving_inventory(inventory_df: pd.DataFrame | None, sales_df: pd.DataFrame | None, months: int = 3, cover_months: float = 4.0) -> pd.DataFrame:
    """Stock levels that exceed several months of recent demand (excess inventory)."""
    columns = ["product_name", "warehouse_name", "quantity_on_hand", "monthly_demand", "months_of_cover", "stock_value"]
    if _empty(inventory_df):
        return pd.DataFrame(columns=columns)
    valid = valid_sales(sales_df)
    demand: dict[int, float] = {}
    if not _empty(valid):
        max_date = valid["order_date"].max()
        window = valid[valid["order_date"] > max_date - pd.DateOffset(months=months)]
        demand = (window.groupby("product_id")["quantity"].sum() / float(months)).to_dict()
    work = inventory_df.copy()
    work["monthly_demand"] = work["product_id"].map(demand).fillna(0.0).round(2)
    work["months_of_cover"] = np.where(work["monthly_demand"] > 0, work["quantity_on_hand"] / work["monthly_demand"], np.inf).round(2)
    excess = work[(work["monthly_demand"] > 0) & (work["months_of_cover"] >= cover_months) & (work["stock_status"] == "Healthy")]
    if excess.empty:
        return pd.DataFrame(columns=columns)
    return excess.sort_values("stock_value", ascending=False)[columns].reset_index(drop=True)
