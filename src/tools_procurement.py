"""Procurement and cross-module strategy tools (validated, read-only)."""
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
    _records,
)
from src.recommendations import generate_recommendations, recommendations_to_dataframe
from src.tools_base import _filter_text, _growth_sentence, _period


def _on_time_text(value: Any) -> str:
    if value is None or pd.isna(value):
        return "n/a"
    return f"{float(value):.1f}%"


class ProcurementTools:
    # ------------------------------------------------------------- procurement
    def procurement_summary(self, start_date: Any = None, end_date: Any = None, supplier: str | None = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        bi = self._bi(start, end)
        po = bi.purchase_orders
        if supplier and not po.empty:
            po = po[po["supplier_name"].astype(str).str.lower() == supplier.lower()]
        kpi = an.kpi_procurement(po, as_of=bi.as_of)
        performance = an.supplier_performance(po, bi.suppliers, as_of=bi.as_of)
        if supplier and not performance.empty:
            performance = performance[performance["supplier_name"].astype(str).str.lower() == supplier.lower()]
        monthly = an.monthly_procurement(po)
        period = _period(start, end)
        filters = _filter_text(supplier=supplier)

        top_supplier = None
        if not performance.empty and float(performance["total_spend"].sum()) > 0:
            top_supplier = performance.sort_values("total_spend", ascending=False).iloc[0]

        lines = [f"**Procurement summary** for {period}{filters}:", ""]
        lines.append(f"- **Total purchase value:** {money(kpi['total_purchase_value'])} across {number(kpi['po_count'])} purchase orders (average {money(kpi['avg_po_value'])} per order)")
        lines.append(f"- **Received:** {number(kpi['received_count'])} orders - **Pending:** {number(kpi['pending_count'])} orders ({money(kpi['pending_value'])}) - **Delayed:** {number(kpi['delayed_count'])} orders ({money(kpi['delayed_value'])})")
        lines.append(f"- **On-time delivery rate:** {pct(kpi['on_time_rate_pct'])}" + (f" (average lead time {kpi['avg_lead_time_days']:.1f} days)" if kpi["avg_lead_time_days"] is not None else ""))
        if top_supplier is not None:
            lines.append(
                f"- **Top supplier by spend:** {top_supplier['supplier_name']} - {money(top_supplier['total_spend'])} "
                f"({pct(top_supplier['spend_share_pct'])} of spend) across {int(top_supplier['po_count'])} order(s)"
            )
        if kpi["po_count"] == 0:
            lines.extend(["", "No purchase orders were recorded for this scope."])

        table = performance.head(8) if not performance.empty else None
        return ToolResult(
            tool="procurement_summary", title="Procurement summary", narrative="\n".join(lines),
            summary={
                **kpi, "period": period, "supplier": supplier,
                "top_supplier": str(top_supplier["supplier_name"]) if top_supplier is not None else None,
                "top_supplier_spend": float(top_supplier["total_spend"]) if top_supplier is not None else None,
                "suppliers": _records(performance, 8),
            },
            table=table, table_title="Supplier scorecard",
            chart=_line_chart(monthly["month"], monthly["spend"], "Purchase spend", "Month", "Purchase spend (USD)") if not monthly.empty else None,
            sources=["purchase_orders", "purchase_order_items", "suppliers"],
            follow_ups=["Which supplier has the best performance?", "Which purchase orders are delayed?", "Which purchase orders are still pending?"],
        )

    def supplier_performance(self, supplier: str | None = None, limit: int = 8) -> ToolResult:
        limit = _clamp_int(limit, 1, 20, 8)
        bi = self._bi()
        performance = an.supplier_performance(bi.purchase_orders_all, bi.suppliers, as_of=bi.as_of)
        filters = _filter_text(supplier=supplier)
        if supplier and not performance.empty:
            performance = performance[performance["supplier_name"].astype(str).str.lower() == supplier.lower()]
        if performance.empty:
            return ToolResult(
                tool="supplier_performance", title="Supplier performance",
                narrative=f"No supplier performance records match this scope{filters}.",
                summary={"suppliers": []}, table=None, sources=["suppliers", "purchase_orders"],
                follow_ups=["What are the total procurement costs?"],
            )
        top = performance.iloc[0]
        lines = [
            f"**{top['supplier_name']}** has the best overall supplier performance score: **{float(top['performance_score']):.0f}/100** "
            f"(grade {top['grade']}), based on a quality rating of {float(top['rating']):.1f}/5 and an on-time delivery rate of "
            f"{_on_time_text(top['on_time_rate_pct'])} across {int(top['received_count'])} received order(s).",
            "",
            f"**Supplier scorecard** (top {min(limit, len(performance))}):",
            "",
        ]
        for index, row in enumerate(performance.head(limit).itertuples(), start=1):
            lines.append(
                f"{index}. **{row.supplier_name}** ({row.category}, {row.country}) - score {float(row.performance_score):.0f}/100 "
                f"(grade {row.grade}), rating {float(row.rating):.1f}/5, on-time {_on_time_text(row.on_time_rate_pct)}, "
                f"spend {money(row.total_spend)} across {int(row.po_count)} order(s), {int(row.delayed_orders)} delayed"
            )
        if len(performance) > 1:
            worst = performance.iloc[-1]
            lines.extend([
                "",
                f"Lowest-scoring supplier: **{worst['supplier_name']}** with {float(worst['performance_score']):.0f}/100 "
                f"(grade {worst['grade']}, rating {float(worst['rating']):.1f}/5, on-time {_on_time_text(worst['on_time_rate_pct'])}).",
            ])
        return ToolResult(
            tool="supplier_performance", title="Supplier performance", narrative="\n".join(lines),
            summary={
                "best_supplier": str(top["supplier_name"]), "best_score": float(top["performance_score"]),
                "best_grade": str(top["grade"]), "suppliers": _records(performance, limit),
            },
            table=performance.head(limit), table_title="Supplier performance scorecard",
            chart=_bar_chart(performance.head(limit)["performance_score"], performance.head(limit)["supplier_name"], "Score", "h", "Score (0-100)", "Supplier"),
            sources=["suppliers", "purchase_orders", "purchase_order_items"],
            follow_ups=["Which purchase orders are delayed?", "What are the total procurement costs?"],
        )

    def delayed_purchase_orders(self, supplier: str | None = None, limit: int = 10) -> ToolResult:
        limit = _clamp_int(limit, 1, 20, 10)
        bi = self._bi()
        po = bi.purchase_orders_all
        if supplier and not po.empty:
            po = po[po["supplier_name"].astype(str).str.lower() == supplier.lower()]
        delayed = an.delayed_purchase_orders(po, as_of=bi.as_of)
        filters = _filter_text(supplier=supplier)
        if delayed.empty:
            return ToolResult(
                tool="delayed_purchase_orders", title="Delayed purchase orders",
                narrative=f"No purchase orders are currently delayed{filters}.",
                summary={"delayed_orders": 0, "delayed_value": 0.0}, table=None,
                sources=["purchase_orders", "suppliers"],
                follow_ups=["What are the total procurement costs?", "Which supplier has the best performance?"],
            )
        count = int(len(delayed))
        value = float(delayed["total_amount"].sum())
        longest = delayed.sort_values("delay_days", ascending=False).iloc[0]
        lines = [
            f"**{count} purchase order(s) are delayed**, worth **{money(value)}** in total{filters}. "
            f"The longest delay is **{longest['po_number']}** from **{longest['supplier_name']}**, "
            f"{int(longest['delay_days'])} days past its expected delivery date ({money(longest['total_amount'])}).",
            "", f"**Delayed purchase orders** (top {min(limit, count)}):", "",
        ]
        for row in delayed.head(limit).itertuples():
            expected = row.expected_delivery_date.strftime("%d %b %Y") if hasattr(row.expected_delivery_date, "strftime") else str(row.expected_delivery_date)
            lines.append(
                f"- **{row.po_number}** - {row.supplier_name}: {money(row.total_amount)}, expected {expected}, "
                f"{int(row.delay_days)} day(s) late ({row.status})"
            )
        return ToolResult(
            tool="delayed_purchase_orders", title="Delayed purchase orders", narrative="\n".join(lines),
            summary={
                "delayed_orders": count, "delayed_value": round(value, 2),
                "longest_delay_days": int(longest["delay_days"]), "longest_po": str(longest["po_number"]),
                "longest_supplier": str(longest["supplier_name"]), "rows": _records(delayed, limit),
            },
            table=delayed.head(limit), table_title="Delayed purchase orders",
            chart=None, sources=["purchase_orders", "suppliers"],
            follow_ups=["Which supplier has the best performance?", "What are the total procurement costs?"],
        )

    def pending_purchase_orders(self, supplier: str | None = None, limit: int = 10) -> ToolResult:
        limit = _clamp_int(limit, 1, 20, 10)
        bi = self._bi()
        prepared = an.prepare_purchase_orders(bi.purchase_orders_all, as_of=bi.as_of)
        filters = _filter_text(supplier=supplier)
        if supplier and not prepared.empty:
            prepared = prepared[prepared["supplier_name"].astype(str).str.lower() == supplier.lower()]
        pending = prepared[prepared["is_pending"] == True].sort_values("expected_delivery_date") if not prepared.empty else prepared  # noqa: E712
        if pending.empty:
            return ToolResult(
                tool="pending_purchase_orders", title="Pending purchase orders",
                narrative=f"No pending or approved purchase orders{filters}.",
                summary={"pending_orders": 0, "pending_value": 0.0}, table=None,
                sources=["purchase_orders", "suppliers"],
                follow_ups=["Which purchase orders are delayed?"],
            )
        count = int(len(pending))
        value = float(pending["total_amount"].sum())
        reference = pd.Timestamp(bi.as_of)
        overdue = pending[pending["expected_delivery_date"] < reference]
        lines = [
            f"**{count} purchase order(s) are pending or approved**, worth **{money(value)}** in total{filters}."
            + (f" {len(overdue)} of them ({money(float(overdue['total_amount'].sum()))}) are already past their expected delivery date." if not overdue.empty else ""),
            "", f"**Pending purchase orders** (next {min(limit, count)} by expected date):", "",
        ]
        for row in pending.head(limit).itertuples():
            expected = row.expected_delivery_date.strftime("%d %b %Y") if hasattr(row.expected_delivery_date, "strftime") else str(row.expected_delivery_date)
            days_to_expected = int((row.expected_delivery_date - reference).days) if hasattr(row.expected_delivery_date, "days") else 0
            timing = f"{abs(days_to_expected)} day(s) overdue" if days_to_expected < 0 else f"due in {days_to_expected} day(s)"
            lines.append(
                f"- **{row.po_number}** - {row.supplier_name}: {money(row.total_amount)}, expected {expected} ({timing}), status {row.status}"
            )
        table = pending.head(limit)[["po_number", "supplier_name", "order_date", "expected_delivery_date", "status", "total_amount", "delay_days"]]
        return ToolResult(
            tool="pending_purchase_orders", title="Pending purchase orders", narrative="\n".join(lines),
            summary={
                "pending_orders": count, "pending_value": round(value, 2),
                "overdue_pending": int(len(overdue)), "rows": _records(table, limit),
            },
            table=table, table_title="Pending purchase orders",
            chart=None, sources=["purchase_orders", "suppliers"],
            follow_ups=["Which purchase orders are delayed?", "Which supplier has the best performance?"],
        )

    # ---------------------------------------------------------- strategy tools
    def business_overview(self, start_date: Any = None, end_date: Any = None) -> ToolResult:
        start, end = _parse_date(start_date), _parse_date(end_date)
        bi = self._bi(start, end)
        period = _period(start, end)
        kpis = bi.all_kpis()
        sales, inv, fin, hr, proc = kpis["sales"], kpis["inventory"], kpis["finance"], kpis["hr"], kpis["procurement"]
        alerts = bi.alerts()[:3]
        recommendations = bi.recommendations(limit=3)
        monthly = bi.monthly_finance(months=12)

        lines = [f"**Executive business overview** - {period}", ""]
        lines.append(
            f"**Financials.** Revenue {money(fin['revenue'])}, gross profit {money(fin['gross_profit'])} ({pct(fin['gross_margin_pct'])}), "
            f"operating expenses {money(fin['opex'])}, net profit {money(fin['net_profit'])} ({pct(fin['net_margin_pct'])} net margin)."
        )
        lines.append(
            f"**Sales.** {number(sales['orders'])} orders worth {money(sales['revenue'])} (average order value {money(sales['aov'])}). "
            f"{_growth_sentence(sales['growth_pct'], sales['revenue_latest_12m'], sales['revenue_previous_12m'])} "
            + (f"Top product: {sales['best_product']}; " if sales["best_product"] else "")
            + (f"top region: {sales['best_region']}." if sales["best_region"] else "")
        )
        lines.append(
            f"**Inventory.** {money(inv['inventory_value'])} at cost across {inv['locations']} warehouses; "
            f"{inv['low_stock_products']} low-stock product(s) and {inv['out_of_stock_products']} out-of-stock product(s)."
        )
        lines.append(
            f"**Workforce.** {hr['total_employees']} employees; average salary {money(hr['avg_salary'])}; "
            f"attendance {pct(hr['attendance_rate'])}; {hr['open_positions']} open position(s)."
        )
        lines.append(
            f"**Procurement.** {money(proc['total_purchase_value'])} purchase value across {proc['po_count']} orders; "
            f"{proc['delayed_count']} delayed; on-time delivery {pct(proc['on_time_rate_pct'])}."
        )
        if alerts:
            lines.extend(["", "**Key alerts:**"])
            for alert in alerts:
                lines.append(f"- **[{alert['severity']}] {alert['title']}:** {alert['message']}")
        if recommendations:
            lines.extend(["", "**Recommended priorities:**"])
            for index, rec in enumerate(recommendations, start=1):
                lines.append(f"{index}. **{rec['title']}** ({rec['module']}) - {rec['action']}")
        lines.extend(["", "*Figures are computed from the ERP database; recommendations are rule-based suggestions, not predictions.*"])

        rec_table = recommendations_to_dataframe(recommendations)[["severity", "module", "title", "action"]] if recommendations else None
        return ToolResult(
            tool="business_overview", title="Executive business overview", narrative="\n".join(lines),
            summary={"period": period, "kpis": kpis, "alerts": alerts, "recommendations": recommendations},
            table=rec_table, table_title="Recommended priorities",
            chart=_line_chart(monthly["month"], monthly["net_profit"], "Net profit", "Month", "Net profit (USD)") if not monthly.empty else None,
            sources=["sales_orders", "sales_order_items", "inventory", "expenses", "invoices", "employees", "attendance", "purchase_orders", "suppliers"],
            follow_ups=["What are the biggest business problems?", "Recommend actions to improve profitability.", "Show outstanding payments."],
        )

    def business_recommendations(self, limit: int = 5, module: str | None = None) -> ToolResult:
        limit = _clamp_int(limit, 1, 10, 5)
        bi = self._bi()
        recommendations = generate_recommendations(bi, limit=20)
        if module:
            recommendations = [item for item in recommendations if item["module"].lower() == str(module).lower()]
        recommendations = recommendations[:limit]
        if not recommendations:
            return ToolResult(
                tool="business_recommendations", title="Business recommendations",
                narrative="No material issues were detected by the recommendation rules in the current data. The main KPIs are within their configured thresholds.",
                summary={"count": 0, "module": module, "recommendations": []}, table=None,
                sources=["sales_orders", "inventory", "expenses", "invoices", "purchase_orders", "employees", "attendance"],
                follow_ups=["Give me a complete business performance analysis.", "What are the total sales?"],
            )
        scope = f" for {module}" if module else ""
        lines = [
            f"Based on the current ERP data, here are the **top {len(recommendations)} recommended action(s)**{scope}:",
            "",
        ]
        for index, rec in enumerate(recommendations, start=1):
            lines.append(f"**{index}. [{rec['severity']}] {rec['title']}** ({rec['module']})")
            lines.append(f"- **Issue:** {rec['issue']}")
            lines.append(f"- **Supporting data:** {rec['evidence']}")
            lines.append(f"- **Business impact:** {rec['impact']}")
            lines.append(f"- **Suggested action:** {rec['action']}")
            lines.append("")
        lines.append("*These are rule-based suggestions derived from current metrics, not predictions.*")
        table = recommendations_to_dataframe(recommendations)[["severity", "module", "title", "issue", "evidence", "impact", "action"]]
        return ToolResult(
            tool="business_recommendations", title="Business recommendations", narrative="\n".join(lines),
            summary={"count": len(recommendations), "module": module, "recommendations": recommendations},
            table=table, table_title="Prioritised recommendations",
            chart=None,
            sources=["sales_orders", "inventory", "expenses", "invoices", "purchase_orders", "suppliers", "employees", "attendance", "recruitment"],
            follow_ups=["Give me a complete business performance analysis.", "Show outstanding payments.", "Which products need restocking?"],
        )
