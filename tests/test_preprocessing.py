"""Data quality, validation and CSV import tests."""
from __future__ import annotations

import io

import pandas as pd
import pytest

from database.queries import get_table_counts
from src.preprocessing import (
    IMPORT_SCHEMAS,
    clean_dataframe,
    data_quality_report,
    detect_outliers,
    import_dataframe,
    inspect_dataframe,
    load_csv,
    sample_template,
    validate_import,
)


# ---------------------------------------------------------------------------
# Inspection, cleaning, outliers
# ---------------------------------------------------------------------------
def test_inspect_dataframe_detects_missing_and_duplicates():
    df = pd.DataFrame({"a": [1, 2, None], "b": ["x", "x", "y"], "c": [1.0, 1.0, 1.0]})
    info = inspect_dataframe(df)
    assert info["rows"] == 3
    assert info["columns"] == 3
    assert info["missing_cells"] == 1
    assert info["missing_pct"] == pytest.approx(11.11, abs=0.01)
    assert info["duplicate_rows"] == 0
    assert info["missing"].set_index("column").loc["a", "missing"] == 1

    duplicated = pd.DataFrame({"a": [1, 1, 2], "b": ["x", "x", "y"]})
    assert inspect_dataframe(duplicated)["duplicate_rows"] == 1


def test_detect_outliers_iqr():
    df = pd.DataFrame({"value": [10, 11, 12, 11, 10, 1000], "label": list("abcdef")})
    result = detect_outliers(df)
    assert result["method"] == "IQR"
    assert result["total_outlier_rows"] == 1
    row = result["summary"].iloc[0]
    assert row["column"] == "value"
    assert row["outliers"] == 1
    assert row["upper_bound"] > 12
    assert len(result["outlier_rows"]) == 1


def test_clean_dataframe_trims_drops_duplicates_and_empty_rows():
    df = pd.DataFrame({
        "name": ["  Acme ", "Acme", "Beta", None],
        "value": [1, 1, 2, None],
    })
    cleaned, report = clean_dataframe(df)
    assert report["rows_before"] == 4
    assert report["empty_rows_removed"] == 1
    assert report["duplicates_removed"] == 1
    assert report["rows_after"] == 2
    assert set(cleaned["name"].tolist()) == {"Acme", "Beta"}


def test_data_quality_report_flags_issues():
    df = pd.DataFrame({
        "amount": [10, 10, 10, 10, 10, 5000],
        "note": [None, "ok", "ok", "ok", "ok", "ok"],
        "empty": [None] * 6,
    })
    report = data_quality_report(df, "expenses")
    assert report["rows"] == 6
    assert report["missing_cells"] == 7
    assert report["outlier_rows"] == 1
    assert 0 <= report["quality_score"] < 100
    assert any("missing" in issue.lower() for issue in report["issues"])
    assert any("outlier" in issue.lower() for issue in report["issues"])
    assert not report["missing"].empty


def test_data_quality_report_clean_data_scores_high():
    df = pd.DataFrame({"a": [1, 2, 3, 4], "b": [4, 5, 6, 7]})
    report = data_quality_report(df)
    assert report["missing_cells"] == 0
    assert report["duplicate_rows"] == 0
    assert report["quality_score"] == 100.0


# ---------------------------------------------------------------------------
# Import validation
# ---------------------------------------------------------------------------
def test_validate_import_valid_customers(validation_engine):
    df = pd.DataFrame(IMPORT_SCHEMAS["customers"]["template"])
    result = validate_import(df, "customers", validation_engine)
    assert result.valid
    assert not result.errors
    assert len(result.normalized) == 2
    assert result.duplicate_rows == 0


def test_validate_import_missing_required_column(validation_engine):
    df = pd.DataFrame({"name": ["X"], "industry": ["Retail"]})
    result = validate_import(df, "customers", validation_engine)
    assert not result.valid
    assert any("Missing required column" in error for error in result.errors)
    assert result.normalized.empty


def test_validate_import_invalid_dates_amounts_and_duplicates(validation_engine):
    df = pd.DataFrame({
        "expense_date": ["2026-01-10", "2026-01-10", "not-a-date"],
        "category": ["Training", "Training", "Training"],
        "description": ["Workshop", "Workshop", "Other"],
        "amount": [1200, 1200, "abc"],
    })
    result = validate_import(df, "expenses", validation_engine)
    assert not result.valid
    assert any("expense_date" in error for error in result.errors)
    assert any("amount" in error for error in result.errors)
    assert result.duplicate_rows == 1
    assert any("duplicate" in warning.lower() for warning in result.warnings)
    assert result.invalid_rows >= 1


def test_validate_import_negative_amount_and_bad_quantity(validation_engine):
    expenses = pd.DataFrame([{"expense_date": "2026-01-10", "category": "Training", "description": "X", "amount": -5}])
    result = validate_import(expenses, "expenses", validation_engine)
    assert not result.valid
    assert any("negative" in error.lower() for error in result.errors)

    sales = pd.DataFrame([{
        "order_number": "SO-BAD", "order_date": "2026-01-10", "customer_id": 1, "region": "North America",
        "product_id": 1, "quantity": 0, "unit_price": 10,
    }])
    result = validate_import(sales, "sales_orders", validation_engine)
    assert not result.valid
    assert any("quantity" in error for error in result.errors)


def test_validate_import_foreign_key_violation(validation_engine):
    df = pd.DataFrame([{
        "expense_date": "2026-01-10", "category": "Training", "description": "X", "amount": 100, "department_id": 999,
    }])
    result = validate_import(df, "expenses", validation_engine)
    assert not result.valid
    assert any("non-existent departments" in error for error in result.errors)


def test_validate_import_unknown_columns_warn_and_unsupported_table(validation_engine):
    df = pd.DataFrame(IMPORT_SCHEMAS["customers"]["template"])
    df["unexpected_extra"] = "ignored"
    result = validate_import(df, "customers", validation_engine)
    assert result.valid
    assert any("Unexpected column" in warning for warning in result.warnings)
    assert "unexpected_extra" not in result.normalized.columns

    unsupported = validate_import(df, "not_a_table", validation_engine)
    assert not unsupported.valid
    assert any("Unsupported" in error for error in unsupported.errors)


# ---------------------------------------------------------------------------
# Import execution
# ---------------------------------------------------------------------------
def test_import_customers_deduplicates(import_engine):
    before = get_table_counts(import_engine)["customers"]
    df = pd.DataFrame(IMPORT_SCHEMAS["customers"]["template"])
    first = import_dataframe(df, "customers", import_engine)
    assert first.inserted == 2 and first.skipped == 0 and not first.errors
    assert get_table_counts(import_engine)["customers"] == before + 2

    second = import_dataframe(df, "customers", import_engine)
    assert second.inserted == 0 and second.skipped == 2 and not second.errors
    assert get_table_counts(import_engine)["customers"] == before + 2


def test_import_sales_flat_creates_order_and_items(import_engine):
    before = get_table_counts(import_engine)
    df = pd.DataFrame([
        {
            "order_number": "SO-2026-9001", "order_date": "2026-01-20", "customer_id": 1, "region": "North America",
            "status": "Completed", "product_id": 1, "quantity": 2, "unit_price": 20.0, "discount_pct": 10,
            "sales_rep_id": 1, "payment_terms": "Net 30",
        },
        {
            "order_number": "SO-2026-9001", "order_date": "2026-01-20", "customer_id": 1, "region": "North America",
            "status": "Completed", "product_id": 2, "quantity": 1, "unit_price": 60.0, "discount_pct": 0,
            "sales_rep_id": 1, "payment_terms": "Net 30",
        },
    ])
    result = import_dataframe(df, "sales_orders", import_engine)
    assert result.inserted == 1 and not result.errors
    after = get_table_counts(import_engine)
    assert after["sales_orders"] == before["sales_orders"] + 1
    assert after["sales_order_items"] == before["sales_order_items"] + 2

    from database.connection import create_session
    from database.models import SalesOrder
    from sqlalchemy import select

    session = create_session(import_engine)
    try:
        order = session.execute(select(SalesOrder).where(SalesOrder.order_number == "SO-2026-9001")).scalar_one()
        assert len(order.items) == 2
        assert sorted(item.line_total for item in order.items) == [36.0, 60.0]
    finally:
        session.close()

    again = import_dataframe(df, "sales_orders", import_engine)
    assert again.inserted == 0 and again.skipped == 1 and not again.errors


def test_import_sales_rejects_unknown_customer(import_engine):
    before = get_table_counts(import_engine)["sales_orders"]
    df = pd.DataFrame([{
        "order_number": "SO-2026-BAD", "order_date": "2026-01-20", "customer_id": 999, "region": "North America",
        "product_id": 1, "quantity": 2, "unit_price": 20.0,
    }])
    result = import_dataframe(df, "sales_orders", import_engine)
    assert result.inserted == 0
    assert result.errors and any("non-existent customers" in error for error in result.errors)
    assert get_table_counts(import_engine)["sales_orders"] == before


def test_import_expenses_deduplicates(import_engine):
    before = get_table_counts(import_engine)["expenses"]
    df = pd.DataFrame([
        {"expense_date": "2026-01-20", "category": "Training", "description": "Workshop", "amount": 1250.0, "department_id": 1, "vendor": "Demo Training Co."},
        {"expense_date": "2026-02-10", "category": "Marketing", "description": "Campaign", "amount": 3200.0, "department_id": 2, "vendor": "Demo Media"},
    ])
    first = import_dataframe(df, "expenses", import_engine)
    assert first.inserted == 2 and not first.errors
    second = import_dataframe(df, "expenses", import_engine)
    assert second.inserted == 0 and second.skipped == 2
    assert get_table_counts(import_engine)["expenses"] == before + 2


def test_import_purchase_orders_flat(import_engine):
    before = get_table_counts(import_engine)["purchase_orders"]
    df = pd.DataFrame([{
        "po_number": "PO-2026-9001", "supplier_id": 1, "order_date": "2026-02-01", "expected_delivery_date": "2026-02-15",
        "actual_delivery_date": "", "status": "Pending", "product_id": 1, "quantity": 25, "unit_cost": 410.0, "created_by": "Demo Buyer",
    }])
    result = import_dataframe(df, "purchase_orders", import_engine)
    assert result.inserted == 1 and not result.errors
    again = import_dataframe(df, "purchase_orders", import_engine)
    assert again.inserted == 0 and again.skipped == 1
    assert get_table_counts(import_engine)["purchase_orders"] == before + 1


# ---------------------------------------------------------------------------
# CSV helpers
# ---------------------------------------------------------------------------
def test_sample_template_roundtrip():
    for table in IMPORT_SCHEMAS:
        text = sample_template(table)
        frame = pd.read_csv(io.StringIO(text))
        assert set(IMPORT_SCHEMAS[table]["columns"]) <= set(frame.columns)
        assert len(frame) >= 1


def test_load_csv_from_bytes_and_size_limit():
    raw = b"name,amount\nAlpha,10\nBeta,20\n"
    frame = load_csv(raw)
    assert frame["name"].tolist() == ["Alpha", "Beta"]
    with pytest.raises(ValueError):
        load_csv(raw, max_mb=0.000001)
