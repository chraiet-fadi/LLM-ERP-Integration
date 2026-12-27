"""Business Intelligence facade.

Loads ERP data once per instance (optionally scoped to a date range) and
exposes KPI dictionaries, alerts, recent activity and recommendations. The
dashboards, the AI assistant tools and the report generator all consume this
class so every surface of the application reports identical numbers.
"""
from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
from sqlalchemy.engine import Engine

from database import queries
from database.connection import get_engine
from src import analytics as an


class BusinessIntelligence:
    def __init__(
        self,
        engine: Engine | None = None,
        start: Any = None,
        end: Any = None,
        as_of: Any = None,
    ) -> None:
        self.engine = engine or get_engine()
        self.start = start
        self.end = end
        self.as_of = as_of or date.today()

        self.sales_all = queries.get_sales(engine=self.engine)
        self.sales = an.filter_by_date(self.sales_all, "order_date", start, end)
        self.expenses_all = queries.get_expenses(engine=self.engine)
        self.expenses = an.filter_by_date(self.expenses_all, "expense_date", start, end)
        self.invoices = queries.get_invoices(as_of=self.as_of, engine=self.engine)
        self.payments = queries.get_payments(engine=self.engine)
        self.transactions = queries.get_financial_transactions(engine=self.engine)
        self.inventory = queries.get_inventory(engine=self.engine)
        self.movements = queries.get_stock_movements(limit=500, engine=self.engine)
        self.employees = queries.get_employees(engine=self.engine)
        self.departments = queries.get_departments(engine=self.engine)
        self.attendance = queries.get_attendance(engine=self.engine)
        self.recruitment = queries.get_recruitment(engine=self.engine)
        self.suppliers = queries.get_suppliers(engine=self.engine)
        self.purchase_orders_all = queries.get_purchase_orders(engine=self.engine)
        self.purchase_orders = an.filter_by_date(self.purchase_orders_all, "order_date", start, end)
        self.purchase_order_items = queries.get_purchase_order_items(engine=self.engine)
        self.products = queries.get_products(engine=self.engine)
        self.customers = queries.get_customers(engine=self.engine)
        self.warehouses = queries.get_warehouses(engine=self.engine)

    # ------------------------------------------------------------------ refs
    def reference_date(self) -> pd.Timestamp:
        if self.end is not None:
            return pd.Timestamp(self.end)
        if not self.sales_all.empty:
            return pd.Timestamp(self.sales_all["order_date"].max())
        return pd.Timestamp(self.as_of)

    def _annual_cogs(self) -> float:
        if self.sales_all.empty:
            return 0.0
        ref = self.reference_date()
        valid = an.valid_sales(self.sales_all)
        window = valid[(valid["order_date"] > ref - pd.Timedelta(days=365)) & (valid["order_date"] <= ref)]
        return float(window["cogs"].sum())

    def last_12m_sales(self) -> pd.DataFrame:
        if self.sales_all.empty:
            return self.sales_all
        ref = self.reference_date()
        return self.sales_all[(self.sales_all["order_date"] > ref - pd.Timedelta(days=365)) & (self.sales_all["order_date"] <= ref)]

    # ------------------------------------------------------------------ KPIs
    def sales_kpis(self) -> dict[str, Any]:
        return an.kpi_sales(self.sales_all, self.start, self.end, reference_date=self.reference_date())

    def inventory_kpis(self) -> dict[str, Any]:
        return an.kpi_inventory(self.inventory, annual_cogs=self._annual_cogs())

    def finance_kpis(self) -> dict[str, Any]:
        return an.kpi_finance(self.sales_all, self.expenses_all, self.invoices, self.start, self.end)

    def hr_kpis(self) -> dict[str, Any]:
        return an.kpi_hr(self.employees, self.attendance, self.recruitment, as_of=self.as_of)

    def procurement_kpis(self) -> dict[str, Any]:
        return an.kpi_procurement(self.purchase_orders, as_of=self.as_of)

    def all_kpis(self) -> dict[str, dict[str, Any]]:
        return {
            "sales": self.sales_kpis(),
            "inventory": self.inventory_kpis(),
            "finance": self.finance_kpis(),
            "hr": self.hr_kpis(),
            "procurement": self.procurement_kpis(),
        }

    # -------------------------------------------------------------- analytics
    def monthly_sales(self, months: int | None = None) -> pd.DataFrame:
        return an.monthly_sales(self.sales, months=months)

    def monthly_finance(self, months: int | None = None) -> pd.DataFrame:
        return an.monthly_finance(self.sales, self.expenses, months=months)

    def monthly_procurement(self) -> pd.DataFrame:
        return an.monthly_procurement(self.purchase_orders)

    def supplier_performance(self) -> pd.DataFrame:
        return an.supplier_performance(self.purchase_orders_all, self.suppliers, as_of=self.as_of)

    def recommendations(self, limit: int = 8) -> list[dict[str, Any]]:
        from src.recommendations import generate_recommendations

        return generate_recommendations(self, limit=limit)

    # ---------------------------------------------------------------- alerts
    def alerts(self) -> list[dict[str, Any]]:
        alerts: list[dict[str, Any]] = []
        sales_kpi = self.sales_kpis()
        inv_kpi = self.inventory_kpis()
        fin_kpi = self.finance_kpis()
        proc_kpi = self.procurement_kpis()
        hr_kpi = self.hr_kpis()

        if not self.inventory.empty:
            out_rows = self.inventory[self.inventory["stock_status"] == "Out of Stock"]
            if not out_rows.empty:
                names = sorted(out_rows["product_name"].unique().tolist())
                alerts.append({
                    "severity": "Critical", "module": "Inventory",
                    "title": f"{len(names)} product(s) out of stock",
                    "message": f"Zero stock recorded for {', '.join(names[:4])}{' and others' if len(names) > 4 else ''}. Replenishment is required to avoid lost sales.",
                    "value": float(out_rows["retail_value"].sum()),
                })
            low_rows = self.inventory[self.inventory["stock_status"] == "Low Stock"]
            if not low_rows.empty:
                names = sorted(low_rows["product_name"].unique().tolist())
                alerts.append({
                    "severity": "High", "module": "Inventory",
                    "title": f"{len(names)} product(s) below reorder level",
                    "message": f"Stock is at or below the reorder level for {', '.join(names[:4])}{' and others' if len(names) > 4 else ''} across {len(low_rows)} warehouse records.",
                    "value": float(low_rows["stock_value"].sum()),
                })

        if fin_kpi["overdue_count"] > 0:
            alerts.append({
                "severity": "High" if fin_kpi["overdue_amount"] > 50_000 else "Medium",
                "module": "Finance",
                "title": f"{fin_kpi['overdue_count']} overdue invoice(s)",
                "message": f"${fin_kpi['overdue_amount']:,.0f} of receivables are past due, out of ${fin_kpi['outstanding']:,.0f} total outstanding.",
                "value": fin_kpi["overdue_amount"],
            })

        if proc_kpi["delayed_count"] > 0:
            delayed = an.delayed_purchase_orders(self.purchase_orders_all, as_of=self.as_of)
            top_suppliers = delayed["supplier_name"].value_counts().head(2).index.tolist() if not delayed.empty else []
            alerts.append({
                "severity": "High" if proc_kpi["delayed_count"] >= 5 else "Medium",
                "module": "Procurement",
                "title": f"{proc_kpi['delayed_count']} delayed purchase order(s)",
                "message": f"${proc_kpi['delayed_value']:,.0f} of purchase orders are late"
                           + (f", most affected: {', '.join(top_suppliers)}." if top_suppliers else "."),
                "value": proc_kpi["delayed_value"],
            })

        anomalies = an.expense_anomalies(self.expenses_all, threshold=1.6)
        if not anomalies.empty:
            top = anomalies.iloc[0]
            alerts.append({
                "severity": "Medium", "module": "Finance",
                "title": f"Unusual {top['category']} expense in {top['month']}",
                "message": f"${top['amount']:,.0f} booked versus a three-month average of ${top['trailing_avg']:,.0f} ({top['ratio']:.1f}x). Verify whether the increase is planned.",
                "value": float(top["amount"]),
            })

        if fin_kpi["net_margin_pct"] is not None and fin_kpi["net_margin_pct"] < 8.0:
            alerts.append({
                "severity": "Medium", "module": "Finance",
                "title": "Thin net profit margin",
                "message": f"Net margin for the selected period is {fin_kpi['net_margin_pct']:.1f}% (net profit ${fin_kpi['net_profit']:,.0f} on revenue ${fin_kpi['revenue']:,.0f}).",
                "value": fin_kpi["net_margin_pct"],
            })

        decliners = an.declining_products(self.sales_all, months=3, drop_threshold=-20.0, min_revenue=5000.0)
        if not decliners.empty:
            alerts.append({
                "severity": "Medium", "module": "Sales",
                "title": f"{len(decliners)} product(s) with declining revenue",
                "message": f"Recent quarterly revenue fell by more than 20% for {', '.join(decliners['product_name'].head(3))}. Review pricing, demand and assortment.",
                "value": float(decliners["previous_revenue"].sum() - decliners["recent_revenue"].sum()),
            })

        if hr_kpi["attendance_rate"] is not None and hr_kpi["attendance_rate"] < 86.0:
            alerts.append({
                "severity": "Medium", "module": "HR",
                "title": "Attendance below target",
                "message": f"Attendance rate is {hr_kpi['attendance_rate']:.1f}% across {hr_kpi['attendance_records']:,} recent records, below the 86% internal target.",
                "value": hr_kpi["attendance_rate"],
            })

        if hr_kpi["open_positions"] > 0:
            alerts.append({
                "severity": "Low", "module": "HR",
                "title": f"{hr_kpi['open_positions']} open position(s)",
                "message": f"{hr_kpi['open_positions']} of {hr_kpi['total_openings']} recruitment campaigns are still open.",
                "value": hr_kpi["open_positions"],
            })

        order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
        alerts.sort(key=lambda item: (order.get(item["severity"], 9), -float(item.get("value") or 0)))
        return alerts

    # -------------------------------------------------------- recent activity
    def recent_activity(self, limit: int = 8) -> pd.DataFrame:
        frames: list[pd.DataFrame] = []

        transactions = an.sales_transactions(self.sales_all)
        if not transactions.empty:
            recent_sales = transactions.head(10).copy()
            frames.append(pd.DataFrame({
                "date": recent_sales["order_date"],
                "type": "Sales Order",
                "reference": recent_sales["order_number"],
                "description": recent_sales["customer_name"] + " - " + recent_sales["region"],
                "amount": recent_sales["order_total"],
                "status": recent_sales["status"],
            }))

        po = self.purchase_orders_all
        if not po.empty:
            recent_po = po.sort_values("order_date", ascending=False).head(10)
            frames.append(pd.DataFrame({
                "date": recent_po["order_date"],
                "type": "Purchase Order",
                "reference": recent_po["po_number"],
                "description": recent_po["supplier_name"],
                "amount": recent_po["total_amount"],
                "status": recent_po["status"],
            }))

        if not self.payments.empty:
            recent_pay = self.payments.sort_values("payment_date", ascending=False).head(10)
            frames.append(pd.DataFrame({
                "date": recent_pay["payment_date"],
                "type": "Payment",
                "reference": recent_pay["reference"],
                "description": recent_pay["customer_name"] + " - " + recent_pay["method"],
                "amount": recent_pay["amount"],
                "status": "Received",
            }))

        if not self.employees.empty:
            recent_hires = self.employees.sort_values("hire_date", ascending=False).head(6)
            frames.append(pd.DataFrame({
                "date": recent_hires["hire_date"],
                "type": "New Hire",
                "reference": recent_hires["employee_code"],
                "description": recent_hires["full_name"] + " - " + recent_hires["department_name"],
                "amount": 0.0,
                "status": recent_hires["status"],
            }))

        if not frames:
            return pd.DataFrame(columns=["date", "type", "reference", "description", "amount", "status"])
        combined = pd.concat(frames, ignore_index=True)
        combined["date"] = pd.to_datetime(combined["date"])
        combined = combined.sort_values("date", ascending=False).head(limit).reset_index(drop=True)
        return combined
