"""Database, schema, seeding, integrity and authentication tests."""
from __future__ import annotations

from datetime import date

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from database.connection import create_session, get_table_names
from database.models import SalesOrder, SalesOrderItem
from database.queries import (
    get_data_bounds,
    get_database_summary,
    get_integrity_checks,
    get_invoices,
    get_sales,
    get_table_counts,
)
from database.security import authenticate, can_access, hash_password, verify_password
from database.seed import VALIDATION_EXPECTED, seed_database, seed_validation_dataset

EXPECTED_TABLES = {
    "users", "customers", "suppliers", "departments", "warehouses", "products", "employees",
    "sales_orders", "sales_order_items", "inventory", "stock_movements", "expenses", "invoices",
    "payments", "financial_transactions", "attendance", "recruitment", "purchase_orders",
    "purchase_order_items",
}


def test_all_tables_created(validation_engine):
    assert EXPECTED_TABLES.issubset(set(get_table_names(validation_engine)))


def test_validation_dataset_counts(validation_engine):
    counts = get_table_counts(validation_engine)
    assert counts["sales_orders"] == 4
    assert counts["sales_order_items"] == 5
    assert counts["products"] == 3
    assert counts["inventory"] == 3
    assert counts["invoices"] == 3
    assert counts["purchase_orders"] == 3
    assert counts["employees"] == 3
    assert counts["users"] == 2


def test_relationships_are_queryable(validation_engine):
    session = create_session(validation_engine)
    try:
        order = session.execute(select(SalesOrder).where(SalesOrder.order_number == "SO-2025-0001")).scalar_one()
        assert order.customer.name == "Acme North"
        assert len(order.items) == 2
        products = {item.product.name for item in order.items}
        assert products == {"Product A", "Product B"}
    finally:
        session.close()


def test_foreign_keys_are_enforced(validation_engine):
    session = create_session(validation_engine)
    try:
        session.add(SalesOrderItem(order_id=999999, product_id=1, quantity=1, unit_price=10, discount_pct=0, line_total=10))
        with pytest.raises(IntegrityError):
            session.commit()
    finally:
        session.rollback()
        session.close()


def test_cancelled_order_is_stored_but_excluded_by_analytics(validation_engine):
    sales = get_sales(engine=validation_engine)
    assert set(sales["status"]) == {"Completed", "Shipped", "Cancelled"}
    assert "SO-2025-0003" in set(sales["order_number"])
    assert sales.loc[sales["order_number"] == "SO-2025-0003", "line_total"].sum() == 60.0


def test_validation_expected_values_are_documented():
    assert VALIDATION_EXPECTED["sales_revenue"] == 820.0
    assert VALIDATION_EXPECTED["net_profit_2025"] == 20.0
    assert VALIDATION_EXPECTED["inventory_value"] == 1250.0
    assert VALIDATION_EXPECTED["avg_salary"] == 48000.0
    assert VALIDATION_EXPECTED["attendance_rate"] == 75.0
    assert VALIDATION_EXPECTED["procurement_total"] == 730.0


def test_seed_is_idempotent_without_force(full_engine):
    before = get_table_counts(full_engine)
    result = seed_database(full_engine, force=False, verbose=False)
    after = get_table_counts(full_engine)
    assert result["status"] == "skipped"
    assert before == after


def test_full_dataset_volume_and_bounds(full_engine):
    counts = get_table_counts(full_engine)
    assert counts["customers"] == 72
    assert counts["products"] == 54
    assert counts["employees"] == 64
    assert counts["sales_orders"] > 10_000
    assert counts["sales_order_items"] > 30_000
    assert counts["invoices"] > 10_000
    assert counts["purchase_orders"] > 300
    assert counts["attendance"] > 4_000
    assert counts["stock_movements"] > 5_000
    min_date, max_date = get_data_bounds(full_engine)
    assert min_date == date(2023, 1, 1)
    assert max_date == date(2026, 11, 30)


def test_full_dataset_integrity_checks_pass(full_engine):
    checks = get_integrity_checks(full_engine)
    assert len(checks) >= 8
    failures = [check for check in checks if check["status"] != "OK"]
    assert failures == []


def test_database_summary(full_engine):
    summary = get_database_summary(full_engine)
    assert summary["dialect"] == "sqlite"
    assert summary["total_records"] > 100_000
    assert summary["data_start"] == "2023-01-01"
    assert summary["data_end"] == "2026-11-30"
    assert summary["tables"]["sales_orders"] > 0


def test_invoices_are_consistent(validation_engine):
    invoices = get_invoices(as_of=date(2025, 6, 30), engine=validation_engine)
    overdue = invoices[invoices["is_overdue"] == True]  # noqa: E712
    assert len(overdue) == 1
    assert overdue.iloc[0]["invoice_number"] == "INV-2025-0002"
    assert overdue.iloc[0]["balance"] == 300.0
    assert overdue.iloc[0]["days_overdue"] == 99


def test_password_hash_and_verify():
    stored = hash_password("secret123", salt="unit-test-salt")
    assert stored.startswith("pbkdf2_sha256$")
    assert verify_password("secret123", stored)
    assert not verify_password("wrong", stored)
    assert not verify_password("secret123", "malformed")


def test_authenticate_and_roles(validation_engine):
    admin = authenticate("admin", "admin123", engine=validation_engine)
    analyst = authenticate("analyst", "analyst123", engine=validation_engine)
    assert admin is not None and admin["role"] == "admin"
    assert analyst is not None and analyst["role"] == "analyst"
    assert authenticate("admin", "wrong", engine=validation_engine) is None
    assert authenticate("", "", engine=validation_engine) is None
    assert can_access("admin", "Data Management")
    assert can_access("analyst", "Sales Management")
    assert not can_access("analyst", "Data Management")
    assert not can_access("analyst", "Reports & Exports")


def test_validation_seed_force_rebuilds(validation_engine):
    result = seed_validation_dataset(validation_engine, force=True)
    assert result["status"] == "seeded_validation"
    assert result["counts"]["sales_orders"] == 4
