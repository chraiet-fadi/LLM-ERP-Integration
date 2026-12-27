"""Analytics and Business Intelligence tests against the hand-verified validation dataset."""
from __future__ import annotations

from datetime import date

import pandas as pd
import pytest

from src import analytics as an
from src.business_intelligence import BusinessIntelligence

AS_OF = date(2025, 6, 30)


# ---------------------------------------------------------------------------
# SALES
# ---------------------------------------------------------------------------
def test_sales_kpis_exact(validation_bi):
    kpi = an.kpi_sales(validation_bi.sales_all, reference_date=AS_OF)
    assert kpi["revenue"] == 820.0
    assert kpi["orders"] == 3
    assert kpi["units"] == 27
    assert kpi["aov"] == pytest.approx(273.33, abs=0.01)
    assert kpi["cogs"] == 550.0
    assert kpi["gross_profit"] == 270.0
    assert kpi["gross_margin_pct"] == pytest.approx(32.93, abs=0.01)
    assert kpi["growth_pct"] == 210.0
    assert kpi["revenue_latest_12m"] == 620.0
    assert kpi["revenue_previous_12m"] == 200.0
    assert kpi["best_product"] == "Product B"
    assert kpi["best_product_revenue"] == 420.0
    assert kpi["best_region"] == "North America"
    assert kpi["best_region_revenue"] == 520.0
    assert kpi["unique_products"] == 2
    assert kpi["unique_customers"] == 2
    assert kpi["cancelled_orders"] == 1


def test_sales_kpis_period_filter(validation_bi):
    kpi = an.kpi_sales(validation_bi.sales_all, date(2025, 1, 1), date(2025, 12, 31), reference_date=date(2025, 12, 31))
    assert kpi["revenue"] == 620.0
    assert kpi["orders"] == 2
    assert kpi["units"] == 17
    assert kpi["cogs"] == 450.0
    assert kpi["gross_profit"] == 170.0
    assert kpi["growth_pct"] == 210.0


def test_sales_breakdowns(validation_bi):
    sales = validation_bi.sales_all
    products = an.sales_by_product(sales, top=5)
    assert products.iloc[0]["product_name"] == "Product B"
    assert products.iloc[0]["revenue"] == 420.0
    assert products.iloc[0]["units"] == 7
    assert set(products["product_name"]) == {"Product A", "Product B"}

    regions = an.sales_by_region(sales)
    assert regions["region"].tolist() == ["North America", "Europe"]
    assert regions["revenue"].tolist() == [520.0, 300.0]
    assert regions.iloc[0]["revenue_share_pct"] == pytest.approx(63.41, abs=0.01)

    customers = an.top_customers(sales, top=5)
    assert customers["customer_name"].tolist() == ["Acme North", "EuroTech GmbH"]
    assert customers["revenue"].tolist() == [520.0, 300.0]
    assert customers.iloc[0]["orders"] == 2

    categories = an.sales_by_category(sales)
    assert categories["category"].tolist() == ["Electronics"]


def test_monthly_sales_excludes_cancelled(validation_bi):
    monthly = an.monthly_sales(validation_bi.sales_all)
    assert monthly["month"].tolist() == ["2024-06", "2025-01", "2025-02"]
    assert monthly["revenue"].tolist() == [200.0, 320.0, 300.0]
    assert monthly["orders"].tolist() == [1, 1, 1]
    assert an.monthly_sales(validation_bi.sales_all, months=2)["month"].tolist() == ["2025-01", "2025-02"]


# ---------------------------------------------------------------------------
# INVENTORY
# ---------------------------------------------------------------------------
def test_inventory_kpis_exact(validation_bi):
    kpi = an.kpi_inventory(validation_bi.inventory, annual_cogs=550.0)
    assert kpi["total_units"] == 45
    assert kpi["total_skus"] == 3
    assert kpi["locations"] == 1
    assert kpi["inventory_value"] == 1250.0
    assert kpi["retail_value"] == 1300.0
    assert kpi["potential_margin"] == 50.0
    assert kpi["low_stock_rows"] == 1
    assert kpi["low_stock_products"] == 1
    assert kpi["out_of_stock_rows"] == 1
    assert kpi["out_of_stock_products"] == 1
    assert kpi["healthy_rows"] == 1
    assert kpi["stock_turnover"] == 0.44


def test_stock_alerts_and_suggested_orders(validation_bi):
    alerts = an.stock_alerts(validation_bi.inventory)
    assert len(alerts) == 2
    by_product = alerts.set_index("product_name")
    assert by_product.loc["Product B", "priority"] == "Critical"
    assert by_product.loc["Product B", "suggested_order_qty"] == 10
    assert by_product.loc["Product B", "estimated_order_cost"] == 500.0
    assert by_product.loc["Product A", "priority"] == "High"
    assert by_product.loc["Product A", "shortage_units"] == 5
    assert by_product.loc["Product A", "suggested_order_qty"] == 15
    assert by_product.loc["Product A", "estimated_order_cost"] == 150.0


# ---------------------------------------------------------------------------
# FINANCE
# ---------------------------------------------------------------------------
def test_finance_kpis_exact(validation_bi):
    finance = an.kpi_finance(validation_bi.sales_all, validation_bi.expenses_all, validation_bi.invoices)
    assert finance["revenue"] == 820.0
    assert finance["cogs"] == 550.0
    assert finance["gross_profit"] == 270.0
    assert finance["opex"] == 230.0
    assert finance["total_expenses"] == 780.0
    assert finance["net_profit"] == 40.0
    assert finance["net_margin_pct"] == pytest.approx(4.88, abs=0.01)
    assert finance["outstanding"] == 300.0
    assert finance["overdue_amount"] == 300.0
    assert finance["overdue_count"] == 1
    assert finance["invoice_count"] == 3
    assert finance["paid_count"] == 2
    assert finance["collection_rate_pct"] == pytest.approx(63.41, abs=0.01)


def test_finance_kpis_2025(validation_bi):
    finance = an.kpi_finance(
        validation_bi.sales_all, validation_bi.expenses_all, validation_bi.invoices,
        start=date(2025, 1, 1), end=date(2025, 12, 31),
    )
    assert finance["revenue"] == 620.0
    assert finance["cogs"] == 450.0
    assert finance["gross_profit"] == 170.0
    assert finance["opex"] == 150.0
    assert finance["net_profit"] == 20.0
    assert finance["net_margin_pct"] == pytest.approx(3.23, abs=0.01)


def test_monthly_finance(validation_bi):
    monthly = an.monthly_finance(validation_bi.sales_all, validation_bi.expenses_all).set_index("month")
    assert monthly.loc["2025-01", "revenue"] == 320.0
    assert monthly.loc["2025-01", "opex"] == 100.0
    assert monthly.loc["2025-01", "net_profit"] == 20.0
    assert monthly.loc["2025-02", "net_profit"] == 0.0
    assert monthly.loc["2024-12", "net_profit"] == -80.0
    assert monthly.loc["2024-06", "net_profit"] == 100.0


def test_expense_breakdown_and_receivables(validation_bi):
    breakdown = an.expense_breakdown(validation_bi.expenses_all).set_index("category")
    assert breakdown.loc["Rent & Facilities", "amount"] == 180.0
    assert breakdown.loc["Marketing", "amount"] == 50.0
    assert breakdown["amount"].sum() == 230.0

    receivables = an.receivables_table(validation_bi.invoices)
    assert len(receivables) == 1
    assert receivables.iloc[0]["invoice_number"] == "INV-2025-0002"
    assert receivables.iloc[0]["balance"] == 300.0
    assert receivables.iloc[0]["days_overdue"] == 99
    assert receivables.iloc[0]["aging_bucket"] == "90+ days"

    aging = an.aging_summary(validation_bi.invoices).set_index("aging_bucket")
    assert aging.loc["90+ days", "balance"] == 300.0


def test_expense_anomaly_detection():
    rows = [
        {"id": 1, "expense_date": pd.Timestamp(2025, 1, 15), "category": "Marketing", "amount": 100.0, "description": "M1"},
        {"id": 2, "expense_date": pd.Timestamp(2025, 2, 15), "category": "Marketing", "amount": 110.0, "description": "M2"},
        {"id": 3, "expense_date": pd.Timestamp(2025, 3, 15), "category": "Marketing", "amount": 105.0, "description": "M3"},
        {"id": 4, "expense_date": pd.Timestamp(2025, 4, 15), "category": "Marketing", "amount": 500.0, "description": "M4"},
    ]
    anomalies = an.expense_anomalies(pd.DataFrame(rows), threshold=1.5)
    assert len(anomalies) == 1
    assert anomalies.iloc[0]["month"] == "2025-04"
    assert anomalies.iloc[0]["ratio"] == pytest.approx(4.76, abs=0.01)
    assert an.expense_anomalies(pd.DataFrame(rows), threshold=10.0).empty


# ---------------------------------------------------------------------------
# HR
# ---------------------------------------------------------------------------
def test_hr_kpis_exact(validation_bi):
    kpi = an.kpi_hr(validation_bi.employees, validation_bi.attendance, validation_bi.recruitment, as_of=AS_OF)
    assert kpi["total_employees"] == 3
    assert kpi["active_employees"] == 3
    assert kpi["on_leave"] == 0
    assert kpi["terminated"] == 0
    assert kpi["departments"] == 2
    assert kpi["avg_salary"] == 48000.0
    assert kpi["median_salary"] == 48000.0
    assert kpi["annual_payroll"] == 144000.0
    assert kpi["monthly_payroll"] == 12000.0
    assert kpi["attendance_rate"] == 75.0
    assert kpi["attendance_records"] == 4
    assert kpi["remote_share_pct"] == 25.0
    assert kpi["open_positions"] == 1
    assert kpi["total_openings"] == 1
    assert kpi["new_hires_12m"] == 0


def test_employees_by_department(validation_bi):
    table = an.employees_by_department(validation_bi.employees, validation_bi.attendance).set_index("department_name")
    assert table.loc["Sales", "headcount"] == 2
    assert table.loc["Sales", "avg_salary"] == 42000.0
    assert table.loc["Sales", "total_salary"] == 84000.0
    assert table.loc["Sales", "attendance_rate_pct"] == 100.0
    assert table.loc["Finance", "headcount"] == 1
    assert table.loc["Finance", "avg_salary"] == 60000.0
    assert table.loc["Finance", "attendance_rate_pct"] == 0.0


def test_attendance_and_recruitment_summary(validation_bi):
    attendance = an.attendance_summary(validation_bi.attendance)
    assert attendance["records"] == 4
    assert attendance["rate_pct"] == 75.0
    assert attendance["avg_hours"] == 8.0
    assert attendance["remote_share_pct"] == 25.0
    status = attendance["by_status"].set_index("status")
    assert status.loc["Present", "records"] == 2
    assert status.loc["Absent", "records"] == 1
    assert status.loc["Remote", "records"] == 1

    recruitment = an.recruitment_summary(validation_bi.recruitment)
    assert recruitment["total"] == 1
    assert recruitment["open"] == 1
    assert recruitment["candidates"] == 40
    assert recruitment["hires"] == 0
    assert recruitment["avg_time_to_close_days"] is None


# ---------------------------------------------------------------------------
# PROCUREMENT
# ---------------------------------------------------------------------------
def test_procurement_kpis_exact(validation_bi):
    kpi = an.kpi_procurement(validation_bi.purchase_orders_all, as_of=AS_OF)
    assert kpi["total_purchase_value"] == 730.0
    assert kpi["po_count"] == 3
    assert kpi["received_count"] == 1
    assert kpi["pending_count"] == 1
    assert kpi["delayed_count"] == 1
    assert kpi["late_received_count"] == 0
    assert kpi["cancelled_count"] == 0
    assert kpi["on_time_rate_pct"] == 100.0
    assert kpi["avg_lead_time_days"] == 10.0
    assert kpi["pending_value"] == 100.0
    assert kpi["delayed_value"] == 450.0
    assert kpi["open_value"] == 550.0
    assert kpi["avg_po_value"] == pytest.approx(243.33, abs=0.01)
    assert kpi["supplier_count"] == 2


def test_supplier_performance_exact(validation_bi):
    performance = an.supplier_performance(validation_bi.purchase_orders_all, validation_bi.suppliers, as_of=AS_OF)
    assert performance.iloc[0]["supplier_name"] == "Supplier One"
    table = performance.set_index("supplier_name")
    one, two = table.loc["Supplier One"], table.loc["Supplier Two"]
    assert one["po_count"] == 2
    assert one["total_spend"] == 280.0
    assert one["received_count"] == 1
    assert one["on_time_rate_pct"] == 100.0
    assert one["performance_score"] == 94.0
    assert one["grade"] == "A"
    assert one["delayed_orders"] == 0
    assert one["spend_share_pct"] == pytest.approx(38.36, abs=0.01)
    assert two["po_count"] == 1
    assert two["total_spend"] == 450.0
    assert two["received_count"] == 0
    assert pd.isna(two["on_time_rate_pct"])
    # With no received orders the score falls back to the quality rating only (3.0/5 = 60).
    assert two["performance_score"] == 60.0
    assert two["grade"] == "C"
    assert two["delayed_orders"] == 1
    assert two["spend_share_pct"] == pytest.approx(61.64, abs=0.01)


def test_delayed_purchase_orders(validation_bi):
    delayed = an.delayed_purchase_orders(validation_bi.purchase_orders_all, as_of=AS_OF)
    assert len(delayed) == 1
    row = delayed.iloc[0]
    assert row["po_number"] == "PO-2025-0002"
    assert row["supplier_name"] == "Supplier Two"
    assert row["total_amount"] == 450.0
    assert row["delay_days"] == 90


# ---------------------------------------------------------------------------
# Edge cases and cross-domain helpers
# ---------------------------------------------------------------------------
def test_product_profitability_and_declining_detection(validation_bi):
    low_margin = an.product_profitability(validation_bi.sales_all, min_revenue=100.0, margin_threshold=20.0)
    assert low_margin["product_name"].tolist() == ["Product B"]
    assert low_margin.iloc[0]["margin_pct"] == pytest.approx(16.67, abs=0.01)

    sales = pd.DataFrame([
        {"order_id": 1, "order_date": pd.Timestamp(2024, 9, 15), "status": "Completed", "product_name": "Widget", "category": "X", "line_total": 500.0, "quantity": 10},
        {"order_id": 2, "order_date": pd.Timestamp(2025, 1, 15), "status": "Completed", "product_name": "Widget", "category": "X", "line_total": 100.0, "quantity": 2},
    ])
    declining = an.declining_products(sales, months=3, drop_threshold=-20.0, min_revenue=100.0)
    assert len(declining) == 1
    assert declining.iloc[0]["product_name"] == "Widget"
    assert declining.iloc[0]["change_pct"] == -80.0


def test_slow_moving_inventory_detection():
    inventory = pd.DataFrame([{
        "product_id": 1, "product_name": "Widget", "warehouse_name": "WH-A",
        "quantity_on_hand": 100, "stock_value": 500.0, "stock_status": "Healthy",
    }])
    sales = pd.DataFrame([{
        "order_date": pd.Timestamp(2025, 3, 1), "status": "Completed", "product_id": 1, "quantity": 30,
    }])
    slow = an.slow_moving_inventory(inventory, sales, months=3, cover_months=4.0)
    assert len(slow) == 1
    assert slow.iloc[0]["monthly_demand"] == 10.0
    assert slow.iloc[0]["months_of_cover"] == 10.0


def test_empty_inputs_are_handled_gracefully():
    empty = pd.DataFrame()
    assert an.kpi_sales(empty)["revenue"] == 0.0
    assert an.kpi_sales(empty)["growth_pct"] is None
    assert an.kpi_inventory(empty)["inventory_value"] == 0.0
    assert an.kpi_finance(empty, empty, empty)["net_profit"] == 0.0
    assert an.kpi_hr(empty, empty, empty)["total_employees"] == 0
    assert an.kpi_procurement(empty)["po_count"] == 0
    assert an.sales_by_product(empty).empty
    assert an.monthly_sales(empty).empty
    assert an.monthly_finance(empty, empty).empty
    assert an.receivables_table(empty).empty
    assert an.expense_anomalies(empty).empty
    assert an.supplier_performance(empty, empty).empty


def test_business_intelligence_matches_direct_analytics(validation_bi):
    kpis = validation_bi.all_kpis()
    assert kpis["sales"]["revenue"] == an.kpi_sales(validation_bi.sales_all, reference_date=validation_bi.reference_date())["revenue"] == 820.0
    assert kpis["inventory"]["inventory_value"] == an.kpi_inventory(validation_bi.inventory, annual_cogs=validation_bi._annual_cogs())["inventory_value"] == 1250.0
    assert kpis["finance"]["net_profit"] == an.kpi_finance(validation_bi.sales_all, validation_bi.expenses_all, validation_bi.invoices)["net_profit"] == 40.0
    assert kpis["hr"]["avg_salary"] == 48000.0
    assert kpis["procurement"]["total_purchase_value"] == 730.0

    alerts = validation_bi.alerts()
    assert alerts
    titles = " ".join(alert["title"] for alert in alerts)
    assert "out of stock" in titles.lower()
    assert "overdue invoice" in titles.lower()

    activity = validation_bi.recent_activity(limit=5)
    assert not activity.empty
    assert {"date", "type", "reference", "description", "amount", "status"} <= set(activity.columns)


# ---------------------------------------------------------------------------
# Full synthetic dataset sanity checks
# ---------------------------------------------------------------------------
def test_full_dataset_business_intelligence(full_engine):
    bi = BusinessIntelligence(full_engine)
    kpis = bi.all_kpis()
    sales, inventory, finance, hr, procurement = (
        kpis["sales"], kpis["inventory"], kpis["finance"], kpis["hr"], kpis["procurement"]
    )
    assert sales["revenue"] > 40_000_000
    assert sales["orders"] > 10_000
    assert sales["growth_pct"] is not None
    assert sales["best_product"] and sales["best_region"]
    assert finance["net_profit"] > 0
    assert finance["net_margin_pct"] > 0
    assert inventory["inventory_value"] > 500_000
    assert inventory["low_stock_products"] >= 3
    assert inventory["out_of_stock_products"] >= 3
    assert hr["total_employees"] >= 55
    assert hr["attendance_rate"] is not None
    assert procurement["po_count"] > 300
    assert procurement["delayed_count"] >= 1
    assert procurement["on_time_rate_pct"] is not None

    alerts = bi.alerts()
    assert len(alerts) >= 4
    titles = " ".join(alert["title"].lower() for alert in alerts)
    assert "out of stock" in titles
    assert "overdue invoice" in titles
    assert "delayed purchase order" in titles

    recommendations = bi.recommendations(limit=15)
    assert len(recommendations) >= 5
    assert all(rec["issue"] and rec["evidence"] and rec["impact"] and rec["action"] for rec in recommendations)
    assert any(rec["module"] == "Inventory" for rec in recommendations)
    assert any(rec["module"] == "Finance" for rec in recommendations)


def test_full_dataset_monthly_totals_reconcile(full_engine):
    bi = BusinessIntelligence(full_engine)
    total = bi.sales_kpis()["revenue"]
    monthly = bi.monthly_sales()
    assert monthly["revenue"].sum() == pytest.approx(total, abs=0.05)
    finance_monthly = bi.monthly_finance()
    assert finance_monthly["revenue"].sum() == pytest.approx(total, abs=0.05)
