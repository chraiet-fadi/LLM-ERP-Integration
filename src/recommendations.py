"""Rule-based business recommendation engine.

Each recommendation is derived from real ERP metrics and contains four parts:
identified issue, supporting data, business impact and suggested action.
The engine never presents forecasts as facts: forward-looking statements are
explicitly conditional.
"""
from __future__ import annotations

from typing import Any

import numpy as np
import pandas as pd

from src import analytics as an
from src.business_intelligence import BusinessIntelligence
from src.formatting import money, number, pct

SEVERITY_ORDER = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}


def _rec(
    rec_id: str,
    module: str,
    severity: str,
    title: str,
    issue: str,
    evidence: str,
    impact: str,
    action: str,
    supporting_data: dict[str, Any],
    confidence: str,
    metric: float,
) -> dict[str, Any]:
    return {
        "id": rec_id,
        "module": module,
        "severity": severity,
        "title": title,
        "issue": issue,
        "evidence": evidence,
        "supporting_data": supporting_data,
        "impact": impact,
        "action": action,
        "confidence": confidence,
        "metric": float(metric or 0.0),
    }


def _monthly_demand(bi: BusinessIntelligence, months: int = 3) -> dict[int, float]:
    if bi.sales_all.empty:
        return {}
    ref = bi.reference_date()
    window = bi.sales_all[
        (bi.sales_all["order_date"] > ref - pd.DateOffset(months=months))
        & (bi.sales_all["order_date"] <= ref)
        & (bi.sales_all["status"] != "Cancelled")
    ]
    if window.empty:
        return {}
    return (window.groupby("product_id")["quantity"].sum() / float(months)).to_dict()


# ---------------------------------------------------------------------------
# Individual detectors
# ---------------------------------------------------------------------------
def _restock(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    inventory = bi.inventory
    if inventory.empty:
        return []
    alerts = inventory[inventory["stock_status"].isin(["Low Stock", "Out of Stock"])]
    if alerts.empty:
        return []
    demand = _monthly_demand(bi)
    supplier_by_product = dict(zip(bi.products["id"], bi.products["supplier_name"])) if not bi.products.empty else {}
    records: list[dict[str, Any]] = []
    for product_name, group in alerts.groupby("product_name"):
        product_id = int(group["product_id"].iloc[0])
        out_of_stock = bool((group["stock_status"] == "Out of Stock").any())
        qty = int(group["quantity_on_hand"].sum())
        reorder = int(group["reorder_level"].sum())
        max_stock = int(group["max_stock_level"].sum())
        suggested = int(max(1, max(reorder * 2, reorder + 5, min(max_stock, reorder * 2)) - qty))
        unit_cost = float(group["unit_cost"].iloc[0])
        unit_price = float(group["unit_price"].iloc[0])
        monthly = float(demand.get(product_id, 0.0))
        est_cost = round(suggested * unit_cost, 2)
        revenue_at_risk = round(monthly * unit_price, 2)
        warehouses = ", ".join(sorted(group["warehouse_name"].unique().tolist()))
        supplier = supplier_by_product.get(product_id) or "the assigned supplier"
        status_text = "out of stock" if out_of_stock else "below its reorder level"
        severity = "Critical" if out_of_stock else "High"
        evidence = (
            f"On hand: {qty} units vs reorder level {reorder} ({warehouses}). "
            f"Recent demand: {monthly:.1f} units/month; suggested replenishment: {suggested} units at an estimated {money(est_cost)}."
        )
        if monthly > 0:
            impact = (
                f"Approximately {monthly:.0f} units of monthly demand, worth about {money(revenue_at_risk)} at list price, "
                "is exposed to stockout until the item is replenished."
            )
        else:
            impact = "No sales were recorded in the last 90 days, but stock is below the configured reorder level and cannot cover unexpected demand."
        records.append(_rec(
            rec_id=f"restock-{product_id}",
            module="Inventory",
            severity=severity,
            title=f"Restock {product_name}",
            issue=f"{product_name} ({group['category'].iloc[0]}) is {status_text} at {warehouses}.",
            evidence=evidence,
            impact=impact,
            action=(
                f"Raise a replenishment order for about {suggested} units (estimated {money(est_cost)}) with {supplier} "
                "and confirm the delivery date; expedite if the item is already out of stock."
            ),
            supporting_data={
                "product_id": product_id,
                "product_name": product_name,
                "sku": str(group["sku"].iloc[0]),
                "warehouses": warehouses,
                "quantity_on_hand": qty,
                "reorder_level": reorder,
                "suggested_order_qty": suggested,
                "estimated_cost": est_cost,
                "monthly_demand": round(monthly, 2),
                "monthly_revenue_at_risk": revenue_at_risk,
            },
            confidence="High",
            metric=revenue_at_risk + (1_000_000 if out_of_stock else 0),
        ))
    records.sort(key=lambda item: item["metric"], reverse=True)
    return records[:3]


def _receivables(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    receivables = an.receivables_table(bi.invoices)
    if receivables.empty:
        return []
    overdue = receivables[receivables["days_overdue"] > 0]
    if overdue.empty:
        return []
    total = float(overdue["balance"].sum())
    count = int(len(overdue))
    by_customer = (
        overdue.groupby("customer_name", as_index=False)
        .agg(balance=("balance", "sum"), invoices=("invoice_number", "count"))
        .sort_values("balance", ascending=False)
    )
    oldest = overdue.sort_values("days_overdue", ascending=False).iloc[0]
    top_customers = by_customer.head(3)
    exposure = ", ".join(f"{row.customer_name} ({money(row.balance)})" for row in top_customers.itertuples())
    severity = "High" if total >= 100_000 else "Medium"
    return [_rec(
        rec_id="overdue-receivables",
        module="Finance",
        severity=severity,
        title="Collect overdue customer invoices",
        issue=f"{count} invoices are past their due date, representing {money(total)} in overdue receivables.",
        evidence=(
            f"Oldest item: {oldest['invoice_number']} from {oldest['customer_name']}, {int(oldest['days_overdue'])} days overdue "
            f"with a balance of {money(oldest['balance'])}. Largest exposures: {exposure}."
        ),
        impact="Overdue receivables tie up working capital and increase the risk of bad debt; the longer an invoice remains unpaid, the lower the recovery probability typically becomes.",
        action="Prioritise collections follow-up for the largest and oldest balances, agree payment plans where needed, and review credit terms for customers with repeated late payments.",
        supporting_data={
            "overdue_invoices": count,
            "overdue_amount": round(total, 2),
            "oldest_invoice": str(oldest["invoice_number"]),
            "oldest_customer": str(oldest["customer_name"]),
            "oldest_days_overdue": int(oldest["days_overdue"]),
            "top_customers": [
                {"customer_name": row.customer_name, "balance": round(float(row.balance), 2), "invoices": int(row.invoices)}
                for row in top_customers.itertuples()
            ],
            "rows": overdue.head(6).to_dict(orient="records"),
        },
        confidence="High",
        metric=total,
    )]


def _delayed_purchase_orders(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    delayed = an.delayed_purchase_orders(bi.purchase_orders_all, as_of=bi.as_of)
    if delayed.empty:
        return []
    count = int(len(delayed))
    value = float(delayed["total_amount"].sum())
    longest = delayed.sort_values("delay_days", ascending=False).iloc[0]
    by_supplier = delayed.groupby("supplier_name", as_index=False).agg(orders=("po_number", "count"), value=("total_amount", "sum")).sort_values("value", ascending=False)
    supplier_text = ", ".join(f"{row.supplier_name} ({int(row.orders)} order(s))" for row in by_supplier.head(3).itertuples())
    severity = "High" if (count >= 5 or value >= 100_000) else "Medium"
    return [_rec(
        rec_id="delayed-purchase-orders",
        module="Procurement",
        severity=severity,
        title="Escalate delayed supplier deliveries",
        issue=f"{count} purchase orders worth {money(value)} are delayed beyond their expected delivery date.",
        evidence=(
            f"Longest delay: {longest['po_number']} from {longest['supplier_name']}, {int(longest['delay_days'])} days past the expected date "
            f"({money(longest['total_amount'])}). Most affected suppliers: {supplier_text}."
        ),
        impact="Late inbound deliveries can trigger stockouts, interrupt operations and force expensive expediting or alternative sourcing.",
        action="Request firm recovery dates from the affected suppliers, escalate the highest-value orders, and adjust safety stock or qualify a second source for critical items.",
        supporting_data={
            "delayed_orders": count,
            "delayed_value": round(value, 2),
            "longest_delay_days": int(longest["delay_days"]),
            "longest_po": str(longest["po_number"]),
            "suppliers": [
                {"supplier_name": row.supplier_name, "orders": int(row.orders), "value": round(float(row.value), 2)}
                for row in by_supplier.head(5).itertuples()
            ],
            "rows": delayed.head(6).to_dict(orient="records"),
        },
        confidence="High",
        metric=value,
    )]


def _expense_spikes(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    anomalies = an.expense_anomalies(bi.expenses_all, threshold=1.6)
    if anomalies.empty:
        return []
    records: list[dict[str, Any]] = []
    for index, row in anomalies.sort_values("amount", ascending=False).head(2).iterrows():
        excess = float(row["amount"]) - float(row["trailing_avg"])
        severity = "High" if (float(row["ratio"]) >= 3.0 and excess >= 50_000) else "Medium"
        records.append(_rec(
            rec_id=f"expense-{row['category']}-{row['month']}",
            module="Finance",
            severity=severity,
            title=f"Review {row['category']} cost spike in {row['month']}",
            issue=(
                f"{row['category']} expenses reached {money(row['amount'])} in {row['month']}, "
                f"{float(row['ratio']):.1f}x the trailing three-month average of {money(row['trailing_avg'])}."
            ),
            evidence=(
                f"Recorded entry: '{row['description']}'. The amount exceeds the trailing average by {money(excess)}."
            ),
            impact="An unusual cost increase of this size directly reduces net profit for the month and may indicate a one-off event or a control gap.",
            action="Verify the underlying invoices and approvals, confirm whether the spend is one-off or recurring, and reflect any recurring increase in the category budget.",
            supporting_data={
                "category": str(row["category"]),
                "month": str(row["month"]),
                "amount": round(float(row["amount"]), 2),
                "trailing_avg": round(float(row["trailing_avg"]), 2),
                "ratio": round(float(row["ratio"]), 2),
                "description": str(row["description"]),
                "excess": round(excess, 2),
            },
            confidence="Medium",
            metric=excess,
        ))
    return records


def _net_margin(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    finance = bi.finance_kpis()
    if finance["revenue"] <= 0 or finance["net_margin_pct"] is None:
        return []
    margin = float(finance["net_margin_pct"])
    if margin >= 10.0:
        return []
    severity = "High" if margin < 3.0 else "Medium"
    return [_rec(
        rec_id="net-margin",
        module="Finance",
        severity=severity,
        title="Improve net profit margin",
        issue=f"Net profit margin is {margin:.1f}% for the selected period ({money(finance['net_profit'])} net profit on {money(finance['revenue'])} revenue).",
        evidence=(
            f"Gross margin is {finance['gross_margin_pct']:.1f}% (revenue {money(finance['revenue'])} minus cost of goods {money(finance['cogs'])}), "
            f"while operating expenses consume {finance['opex_ratio_pct']:.1f}% of revenue ({money(finance['opex'])})."
        ),
        impact="A thin net margin leaves limited buffer for cost inflation, discounting or demand shocks.",
        action="Protect gross margin through supplier cost reviews and targeted price adjustments, and examine the largest operating expense categories for savings opportunities.",
        supporting_data={
            "revenue": finance["revenue"], "cogs": finance["cogs"], "gross_profit": finance["gross_profit"],
            "opex": finance["opex"], "net_profit": finance["net_profit"],
            "gross_margin_pct": finance["gross_margin_pct"], "net_margin_pct": margin,
            "opex_ratio_pct": finance["opex_ratio_pct"],
        },
        confidence="High",
        metric=max(0.0, 10.0 - margin) * 10_000,
    )]


def _declining_products(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    decliners = an.declining_products(bi.sales_all, months=3, drop_threshold=-20.0, min_revenue=5000.0)
    if decliners.empty:
        return []
    decliners = decliners.assign(shortfall=(decliners["previous_revenue"] - decliners["recent_revenue"]).round(2))
    decliners = decliners.sort_values("shortfall", ascending=False)
    top = decliners.head(3)
    total_shortfall = float(decliners["shortfall"].sum())
    worst = top.iloc[0]
    evidence = "; ".join(
        f"{row.product_name} ({money(row.previous_revenue)} to {money(row.recent_revenue)}, {row.change_pct:.0f}%)"
        for row in top.itertuples()
    )
    return [_rec(
        rec_id="declining-products",
        module="Sales",
        severity="Medium",
        title="Address declining product revenue",
        issue=f"{len(decliners)} products recorded a revenue decline of more than 20% in the latest three months compared with the previous three months.",
        evidence=f"Largest declines: {evidence}. Combined quarterly revenue shortfall across all declining products: {money(total_shortfall)}.",
        impact=f"If the recent trend persists, the quarterly shortfall represents roughly {money(total_shortfall * 4)} of annualised revenue (simple extrapolation, not a forecast).",
        action=f"Investigate demand drivers for {worst['product_name']} and the other declining items (pricing, promotions, availability, seasonality), contact key customers and consider targeted offers or assortment changes.",
        supporting_data={
            "declining_product_count": int(len(decliners)),
            "quarterly_shortfall": round(total_shortfall, 2),
            "rows": decliners.head(6).to_dict(orient="records"),
        },
        confidence="Medium",
        metric=total_shortfall,
    )]


def _low_margin_products(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    sales_12m = bi.last_12m_sales()
    low = an.product_profitability(sales_12m, min_revenue=5000.0, margin_threshold=20.0)
    if low.empty:
        return []
    low = low.sort_values("revenue", ascending=False)
    finance = bi.finance_kpis()
    company_margin = finance["gross_margin_pct"] or 0.0
    top = low.head(3)
    evidence = "; ".join(
        f"{row.product_name} ({row.margin_pct:.1f}% margin, {money(row.revenue)} revenue)"
        for row in top.itertuples()
    )
    return [_rec(
        rec_id="low-margin-products",
        module="Sales",
        severity="Medium",
        title="Review low-margin products",
        issue=f"{len(low)} products generated {money(low['revenue'].sum())} of revenue over the last 12 months at gross margins below 20%.",
        evidence=f"Lowest-margin items: {evidence}. Company gross margin over the selected period is {company_margin:.1f}%.",
        impact=f"These products contribute {money(low['profit'].sum())} of gross profit on {money(low['revenue'].sum())} of revenue, well below the company average margin.",
        action="Review purchase costs and list prices for these items, test bundling or minimum order quantities, and consider delisting items that remain unprofitable after cost adjustments.",
        supporting_data={
            "product_count": int(len(low)),
            "revenue": round(float(low["revenue"].sum()), 2),
            "profit": round(float(low["profit"].sum()), 2),
            "company_gross_margin_pct": company_margin,
            "rows": low.head(6).to_dict(orient="records"),
        },
        confidence="High",
        metric=float(low["revenue"].sum()),
    )]


def _supplier_performance(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    performance = an.supplier_performance(bi.purchase_orders_all, bi.suppliers, as_of=bi.as_of)
    if performance.empty:
        return []
    weak = performance[
        (performance["po_count"] >= 2)
        & ((performance["grade"].isin(["C", "D"])) | (performance["rating"] < 3.5))
    ].sort_values("total_spend", ascending=False)
    if weak.empty:
        return []
    weak = weak.head(4)
    parts = []
    for row in weak.itertuples():
        on_time = "n/a" if pd.isna(row.on_time_rate_pct) else f"{row.on_time_rate_pct:.0f}%"
        parts.append(
            f"{row.supplier_name} (score {row.performance_score:.0f}/100, rating {row.rating:.1f}/5, on-time {on_time}, {int(row.delayed_orders)} delayed order(s))"
        )
    return [_rec(
        rec_id="supplier-performance",
        module="Procurement",
        severity="Medium",
        title="Address underperforming suppliers",
        issue=f"{len(weak)} suppliers show weak performance signals (grade C/D or rating below 3.5).",
        evidence="; ".join(parts) + ".",
        impact="Underperforming suppliers increase lead-time risk and can force costly expediting or emergency purchases.",
        action="Share performance scorecards with these suppliers, agree corrective action plans and qualify backup sources for their critical categories.",
        supporting_data={
            "supplier_count": int(len(weak)),
            "rows": weak.to_dict(orient="records"),
        },
        confidence="High",
        metric=float(weak["total_spend"].sum()),
    )]


def _supplier_concentration(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    performance = an.supplier_performance(bi.purchase_orders_all, bi.suppliers, as_of=bi.as_of)
    if performance.empty or performance["total_spend"].sum() <= 0:
        return []
    top = performance.sort_values("total_spend", ascending=False).iloc[0]
    share = float(top["spend_share_pct"])
    if share < 25.0:
        return []
    return [_rec(
        rec_id="supplier-concentration",
        module="Procurement",
        severity="Medium" if share >= 35.0 else "Low",
        title="Reduce supplier concentration risk",
        issue=f"{top['supplier_name']} accounts for {share:.1f}% of total procurement spend ({money(top['total_spend'])}).",
        evidence=f"Spend share is calculated on all non-cancelled purchase orders; {int(top['po_count'])} orders were placed with this supplier.",
        impact="Heavy reliance on a single supplier exposes the business to delivery disruptions and limited negotiating leverage.",
        action="Qualify at least one alternative supplier for the categories bought from this vendor and set a target maximum spend share.",
        supporting_data={
            "supplier_name": str(top["supplier_name"]),
            "spend_share_pct": share,
            "total_spend": float(top["total_spend"]),
            "po_count": int(top["po_count"]),
        },
        confidence="High",
        metric=float(top["total_spend"]),
    )]


def _excess_inventory(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    slow = an.slow_moving_inventory(bi.inventory, bi.sales_all, months=3, cover_months=4.0)
    if slow.empty:
        return []
    total_value = float(slow["stock_value"].sum())
    if total_value < 20_000:
        return []
    top = slow.head(4)
    evidence = "; ".join(
        f"{row.product_name} at {row.warehouse_name} ({row.months_of_cover:.1f} months of cover, {money(row.stock_value)} at cost)"
        for row in top.itertuples()
    )
    return [_rec(
        rec_id="excess-inventory",
        module="Inventory",
        severity="Medium" if total_value >= 100_000 else "Low",
        title="Release capital tied up in excess stock",
        issue=f"{len(slow)} product/warehouse records hold more than four months of recent demand, tying up {money(total_value)} of inventory at cost.",
        evidence=f"Largest positions: {evidence}.",
        impact="Excess stock increases holding costs and the risk of obsolescence, and locks up cash that could fund higher-velocity products.",
        action="Pause replenishment for these items, run targeted promotions or bundles, and review reorder levels using recent demand.",
        supporting_data={
            "records": int(len(slow)),
            "total_stock_value": round(total_value, 2),
            "rows": slow.head(6).to_dict(orient="records"),
        },
        confidence="Medium",
        metric=total_value,
    )]


def _attendance(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    summary = an.attendance_summary(bi.attendance)
    by_department = summary["by_department"]
    if by_department.empty:
        return []
    weak = by_department[by_department["attendance_rate_pct"] < 85.0]
    if weak.empty:
        return []
    evidence = "; ".join(
        f"{row.department_name}: {row.attendance_rate_pct:.1f}% across {int(row.records)} records"
        for row in weak.itertuples()
    )
    return [_rec(
        rec_id="attendance",
        module="HR",
        severity="Medium",
        title="Review low attendance in specific departments",
        issue=f"{len(weak)} department(s) recorded an attendance rate below 85%.",
        evidence=f"Attendance by department: {evidence}. Company-wide rate is {summary['rate_pct']:.1f}%.",
        impact="Persistent absenteeism reduces team capacity and can delay operational and customer-facing work.",
        action="Discuss the pattern with the relevant department managers, check workload and scheduling factors, and apply the attendance policy consistently.",
        supporting_data={
            "company_rate_pct": summary["rate_pct"],
            "rows": weak.to_dict(orient="records"),
        },
        confidence="Medium",
        metric=float(100.0 - weak["attendance_rate_pct"].min()),
    )]


def _recruitment(bi: BusinessIntelligence) -> list[dict[str, Any]]:
    recruitment = bi.recruitment
    if recruitment.empty:
        return []
    open_roles = recruitment[recruitment["status"] == "Open"].copy()
    if open_roles.empty:
        return []
    reference = pd.Timestamp(bi.as_of)
    open_roles["days_open"] = (reference - open_roles["opened_date"]).dt.days
    aged = open_roles[open_roles["days_open"] > 60].sort_values("days_open", ascending=False)
    if aged.empty:
        return []
    evidence = "; ".join(
        f"{row.job_title} ({row.department_name}, {int(row.days_open)} days)"
        for row in aged.head(5).itertuples()
    )
    return [_rec(
        rec_id="open-roles",
        module="HR",
        severity="Low",
        title="Accelerate long-running recruitment campaigns",
        issue=f"{len(aged)} open roles have been open for more than 60 days (oldest: {int(aged['days_open'].max())} days).",
        evidence=f"Aged openings: {evidence}.",
        impact="Long vacancies increase workload on existing staff and can delay projects or service quality.",
        action="Review the pipeline with HR, refresh job postings and interview plans, and consider interim contractors for critical roles.",
        supporting_data={
            "aged_roles": int(len(aged)),
            "rows": aged.head(6)[["job_title", "department_name", "days_open", "candidates_applied"]].to_dict(orient="records"),
        },
        confidence="High",
        metric=float(aged["days_open"].max()),
    )]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------
def generate_recommendations(bi: BusinessIntelligence, limit: int = 8) -> list[dict[str, Any]]:
    """Run all detectors, sort by severity/impact and return up to ``limit`` items."""
    detectors = [
        _restock,
        _receivables,
        _delayed_purchase_orders,
        _expense_spikes,
        _net_margin,
        _declining_products,
        _low_margin_products,
        _supplier_performance,
        _supplier_concentration,
        _excess_inventory,
        _attendance,
        _recruitment,
    ]
    recommendations: list[dict[str, Any]] = []
    for detector in detectors:
        try:
            recommendations.extend(detector(bi))
        except Exception:  # pragma: no cover - defensive: one detector must not break the page
            continue
    recommendations.sort(key=lambda item: (SEVERITY_ORDER.get(item["severity"], 9), -item["metric"]))
    return recommendations[:limit]


def recommendations_to_dataframe(recommendations: list[dict[str, Any]]) -> pd.DataFrame:
    columns = ["severity", "module", "title", "issue", "evidence", "impact", "action", "confidence"]
    if not recommendations:
        return pd.DataFrame(columns=columns)
    rows = [{key: item.get(key) for key in columns} for item in recommendations]
    return pd.DataFrame(rows)[columns]
