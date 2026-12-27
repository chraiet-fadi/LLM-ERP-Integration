"""Data quality, validation and CSV import pipeline.

Supports uploading CSV files for core ERP tables, inspecting data quality
(missing values, duplicates, type issues, outliers), validating foreign keys
and importing clean rows with duplicate protection.
"""
from __future__ import annotations

import io
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Any

import numpy as np
import pandas as pd
from sqlalchemy import select
from sqlalchemy.engine import Engine

from database.connection import create_session, get_engine
from database.models import (
    Customer,
    Department,
    Employee,
    Expense,
    Product,
    PurchaseOrder,
    PurchaseOrderItem,
    SalesOrder,
    SalesOrderItem,
    Supplier,
)

MAX_UPLOAD_MB = 10

IMPORT_SCHEMAS: dict[str, dict[str, Any]] = {
    "customers": {
        "label": "Customers",
        "description": "Customer master data. Existing customer names are skipped.",
        "columns": {
            "name": {"type": "str", "required": True},
            "industry": {"type": "str", "required": True},
            "region": {"type": "str", "required": True},
            "country": {"type": "str", "required": True},
            "email": {"type": "str", "required": False},
            "phone": {"type": "str", "required": False},
            "credit_limit": {"type": "float", "required": False},
        },
        "unique_key": ["name"],
        "foreign_keys": {},
        "template": [
            {"name": "Demo Customer One", "industry": "Retail", "region": "Europe", "country": "Germany", "email": "buyer@demo-one.example", "phone": "+49-555-0100", "credit_limit": 50000},
            {"name": "Demo Customer Two", "industry": "Technology", "region": "North America", "country": "United States", "email": "buyer@demo-two.example", "phone": "+1-555-0101", "credit_limit": 75000},
        ],
    },
    "suppliers": {
        "label": "Suppliers",
        "description": "Supplier master data. Existing supplier names are skipped.",
        "columns": {
            "name": {"type": "str", "required": True},
            "contact_name": {"type": "str", "required": False},
            "email": {"type": "str", "required": False},
            "phone": {"type": "str", "required": False},
            "country": {"type": "str", "required": True},
            "category": {"type": "str", "required": True},
            "rating": {"type": "float", "required": False},
            "payment_terms": {"type": "str", "required": False},
        },
        "unique_key": ["name"],
        "foreign_keys": {},
        "template": [
            {"name": "Demo Supplier One", "contact_name": "Alex Doe", "email": "sales@demo-supplier.example", "phone": "+1-555-0199", "country": "United States", "category": "Electronics", "rating": 4.2, "payment_terms": "Net 30"},
            {"name": "Demo Supplier Two", "contact_name": "Sam Roe", "email": "sales@demo-supplier-two.example", "phone": "+49-555-0198", "country": "Germany", "category": "Industrial", "rating": 3.8, "payment_terms": "Net 45"},
        ],
    },
    "products": {
        "label": "Products",
        "description": "Product catalogue. Existing SKUs are skipped. supplier_id must exist when provided.",
        "columns": {
            "sku": {"type": "str", "required": True},
            "name": {"type": "str", "required": True},
            "category": {"type": "str", "required": True},
            "unit_cost": {"type": "float", "required": True},
            "unit_price": {"type": "float", "required": True},
            "supplier_id": {"type": "int", "required": False},
            "is_active": {"type": "bool", "required": False},
        },
        "unique_key": ["sku"],
        "foreign_keys": {"supplier_id": "suppliers"},
        "template": [
            {"sku": "DEMO-001", "name": "Demo Product One", "category": "Electronics", "unit_cost": 45.0, "unit_price": 79.0, "supplier_id": 1, "is_active": "true"},
            {"sku": "DEMO-002", "name": "Demo Product Two", "category": "Office Supplies", "unit_cost": 3.5, "unit_price": 6.0, "supplier_id": "", "is_active": "true"},
        ],
    },
    "employees": {
        "label": "Employees",
        "description": "Employee records. Existing employee_code values are skipped. department_id must exist.",
        "columns": {
            "employee_code": {"type": "str", "required": True},
            "full_name": {"type": "str", "required": True},
            "email": {"type": "str", "required": True},
            "department_id": {"type": "int", "required": True},
            "position": {"type": "str", "required": True},
            "hire_date": {"type": "date", "required": True},
            "salary": {"type": "float", "required": True},
            "status": {"type": "str", "required": False},
            "gender": {"type": "str", "required": False},
            "phone": {"type": "str", "required": False},
        },
        "unique_key": ["employee_code"],
        "foreign_keys": {"department_id": "departments"},
        "template": [
            {"employee_code": "EMP-9001", "full_name": "Demo Employee", "email": "demo.employee@example.com", "department_id": 1, "position": "Sales Representative", "hire_date": "2026-01-15", "salary": 45000, "status": "Active", "gender": "Female", "phone": "+1-555-0150"},
        ],
    },
    "expenses": {
        "label": "Expenses",
        "description": "Operating expenses. Duplicate rows (same date, category, amount and description) are skipped.",
        "columns": {
            "expense_date": {"type": "date", "required": True},
            "category": {"type": "str", "required": True},
            "description": {"type": "str", "required": True},
            "amount": {"type": "float", "required": True},
            "department_id": {"type": "int", "required": False},
            "vendor": {"type": "str", "required": False},
        },
        "unique_key": ["expense_date", "category", "amount", "description"],
        "foreign_keys": {"department_id": "departments"},
        "template": [
            {"expense_date": "2026-01-20", "category": "Training", "description": "Demo workshop", "amount": 1250.0, "department_id": 3, "vendor": "Demo Training Co."},
            {"expense_date": "2026-02-10", "category": "Marketing", "description": "Demo campaign", "amount": 3200.0, "department_id": 7, "vendor": "Demo Media"},
        ],
    },
    "sales_orders": {
        "label": "Sales orders (flat file)",
        "description": "One row per order line. Orders are grouped by order_number; existing order numbers are skipped. customer_id and product_id must exist.",
        "columns": {
            "order_number": {"type": "str", "required": True},
            "order_date": {"type": "date", "required": True},
            "customer_id": {"type": "int", "required": True},
            "region": {"type": "str", "required": True},
            "status": {"type": "str", "required": False},
            "product_id": {"type": "int", "required": True},
            "quantity": {"type": "int", "required": True},
            "unit_price": {"type": "float", "required": True},
            "discount_pct": {"type": "float", "required": False},
            "sales_rep_id": {"type": "int", "required": False},
            "payment_terms": {"type": "str", "required": False},
        },
        "unique_key": ["order_number", "product_id"],
        "foreign_keys": {"customer_id": "customers", "product_id": "products", "sales_rep_id": "employees"},
        "template": [
            {"order_number": "SO-2026-9001", "order_date": "2026-01-20", "customer_id": 1, "region": "Europe", "status": "Completed", "product_id": 1, "quantity": 2, "unit_price": 429.0, "discount_pct": 5, "sales_rep_id": 1, "payment_terms": "Net 30"},
            {"order_number": "SO-2026-9001", "order_date": "2026-01-20", "customer_id": 1, "region": "Europe", "status": "Completed", "product_id": 2, "quantity": 4, "unit_price": 59.0, "discount_pct": 0, "sales_rep_id": 1, "payment_terms": "Net 30"},
        ],
    },
    "purchase_orders": {
        "label": "Purchase orders (flat file)",
        "description": "One row per purchase order line. Orders are grouped by po_number; existing po numbers are skipped. supplier_id and product_id must exist.",
        "columns": {
            "po_number": {"type": "str", "required": True},
            "supplier_id": {"type": "int", "required": True},
            "order_date": {"type": "date", "required": True},
            "expected_delivery_date": {"type": "date", "required": True},
            "actual_delivery_date": {"type": "date", "required": False},
            "status": {"type": "str", "required": False},
            "product_id": {"type": "int", "required": True},
            "quantity": {"type": "int", "required": True},
            "unit_cost": {"type": "float", "required": True},
            "created_by": {"type": "str", "required": False},
        },
        "unique_key": ["po_number", "product_id"],
        "foreign_keys": {"supplier_id": "suppliers", "product_id": "products"},
        "template": [
            {"po_number": "PO-2026-9001", "supplier_id": 1, "order_date": "2026-02-01", "expected_delivery_date": "2026-02-15", "actual_delivery_date": "", "status": "Pending", "product_id": 1, "quantity": 25, "unit_cost": 410.0, "created_by": "Demo Buyer"},
            {"po_number": "PO-2026-9001", "supplier_id": 1, "order_date": "2026-02-01", "expected_delivery_date": "2026-02-15", "actual_delivery_date": "", "status": "Pending", "product_id": 2, "quantity": 60, "unit_cost": 56.0, "created_by": "Demo Buyer"},
        ],
    },
}

FK_MODELS = {
    "customers": Customer,
    "suppliers": Supplier,
    "departments": Department,
    "employees": Employee,
    "products": Product,
    "sales_orders": SalesOrder,
    "purchase_orders": PurchaseOrder,
}


# ---------------------------------------------------------------------------
# Dataclasses
# ---------------------------------------------------------------------------
@dataclass
class ValidationResult:
    table: str
    valid: bool
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    normalized: pd.DataFrame = field(default_factory=pd.DataFrame)
    row_count: int = 0
    invalid_rows: int = 0
    duplicate_rows: int = 0
    missing_summary: pd.DataFrame = field(default_factory=pd.DataFrame)
    preview: pd.DataFrame = field(default_factory=pd.DataFrame)


@dataclass
class ImportResult:
    table: str
    inserted: int
    skipped: int
    errors: list[str] = field(default_factory=list)
    message: str = ""


# ---------------------------------------------------------------------------
# Loading & inspection
# ---------------------------------------------------------------------------
def load_csv(source: Any, max_mb: int = MAX_UPLOAD_MB) -> pd.DataFrame:
    """Read a CSV from a path or uploaded file object with size protection."""
    if hasattr(source, "size") and source.size is not None and source.size > max_mb * 1024 * 1024:
        raise ValueError(f"File is larger than the {max_mb} MB upload limit.")
    if isinstance(source, (bytes, bytearray)):
        raw = bytes(source)
        if len(raw) > max_mb * 1024 * 1024:
            raise ValueError(f"File is larger than the {max_mb} MB upload limit.")
        return pd.read_csv(io.BytesIO(raw), encoding="utf-8-sig")
    if isinstance(source, str):
        return pd.read_csv(source, encoding="utf-8-sig")
    try:
        return pd.read_csv(source, encoding="utf-8-sig")
    except UnicodeDecodeError:
        if hasattr(source, "seek"):
            source.seek(0)
        return pd.read_csv(source, encoding="latin-1")


def inspect_dataframe(df: pd.DataFrame) -> dict[str, Any]:
    total_cells = int(df.shape[0] * df.shape[1])
    missing_cells = int(df.isna().sum().sum())
    missing = pd.DataFrame({
        "column": df.columns,
        "dtype": [str(dtype) for dtype in df.dtypes],
        "missing": [int(count) for count in df.isna().sum().values],
        "missing_pct": [round(float(pct) * 100, 2) for pct in df.isna().mean().values],
        "unique": [int(df[col].nunique(dropna=True)) for col in df.columns],
    })
    return {
        "rows": int(df.shape[0]),
        "columns": int(df.shape[1]),
        "total_cells": total_cells,
        "missing_cells": missing_cells,
        "missing_pct": round(missing_cells / total_cells * 100, 2) if total_cells else 0.0,
        "duplicate_rows": int(df.duplicated().sum()),
        "memory_kb": round(float(df.memory_usage(deep=True).sum()) / 1024, 2),
        "missing": missing,
        "dtypes": {str(col): str(dtype) for col, dtype in df.dtypes.items()},
    }


def detect_outliers(df: pd.DataFrame, columns: list[str] | None = None, factor: float = 1.5) -> dict[str, Any]:
    """IQR-based outlier detection for numeric columns."""
    numeric = df.select_dtypes(include=[np.number])
    if columns:
        numeric = numeric[[c for c in columns if c in numeric.columns]]
    summary: list[dict[str, Any]] = []
    mask = pd.Series(False, index=df.index)
    for column in numeric.columns:
        series = pd.to_numeric(numeric[column], errors="coerce").dropna()
        if series.empty:
            continue
        q1, q3 = series.quantile(0.25), series.quantile(0.75)
        iqr = q3 - q1
        lower, upper = q1 - factor * iqr, q3 + factor * iqr
        col_mask = (numeric[column] < lower) | (numeric[column] > upper)
        mask = mask | col_mask.fillna(False)
        summary.append({
            "column": str(column),
            "outliers": int(col_mask.sum()),
            "outlier_pct": round(float(col_mask.mean()) * 100, 2),
            "lower_bound": round(float(lower), 2),
            "upper_bound": round(float(upper), 2),
        })
    summary_df = pd.DataFrame(summary, columns=["column", "outliers", "outlier_pct", "lower_bound", "upper_bound"])
    return {
        "method": "IQR",
        "factor": factor,
        "summary": summary_df,
        "total_outlier_rows": int(mask.sum()),
        "outlier_row_pct": round(float(mask.mean()) * 100, 2) if len(df) else 0.0,
        "outlier_rows": df[mask].head(50),
    }


def descriptive_statistics(df: pd.DataFrame) -> pd.DataFrame:
    numeric = df.select_dtypes(include=[np.number])
    if numeric.empty:
        return pd.DataFrame()
    desc = numeric.describe().T
    desc["missing"] = df[numeric.columns].isna().sum().values
    return desc.round(2)


def clean_dataframe(
    df: pd.DataFrame,
    drop_duplicates: bool = True,
    strip_strings: bool = True,
    drop_empty_rows: bool = True,
) -> tuple[pd.DataFrame, dict[str, Any]]:
    """Apply safe, documented cleaning steps and return the cleaned frame + report."""
    cleaned = df.copy()
    rows_before = len(cleaned)
    report: dict[str, Any] = {"rows_before": rows_before}

    if strip_strings:
        for column in cleaned.select_dtypes(include=["object", "string"]).columns:
            cleaned[column] = cleaned[column].astype("string").str.strip()
            cleaned[column] = cleaned[column].replace({"": pd.NA, "nan": pd.NA, "None": pd.NA, "null": pd.NA})
        report["strings_trimmed"] = True

    empty_before = len(cleaned)
    if drop_empty_rows:
        cleaned = cleaned.dropna(how="all")
    report["empty_rows_removed"] = int(empty_before - len(cleaned))

    duplicates_before = len(cleaned)
    if drop_duplicates:
        cleaned = cleaned.drop_duplicates()
    report["duplicates_removed"] = int(duplicates_before - len(cleaned))

    cleaned = cleaned.reset_index(drop=True)
    report["rows_after"] = int(len(cleaned))
    return cleaned, report


def data_quality_report(df: pd.DataFrame, table_name: str | None = None) -> dict[str, Any]:
    inspection = inspect_dataframe(df)
    outliers = detect_outliers(df)
    issues: list[str] = []
    if inspection["missing_cells"]:
        worst = inspection["missing"].sort_values("missing_pct", ascending=False).iloc[0]
        issues.append(
            f"{inspection['missing_cells']} missing cell(s) ({inspection['missing_pct']:.1f}%); most affected column: {worst['column']} ({worst['missing_pct']:.1f}%)."
        )
    if inspection["duplicate_rows"]:
        issues.append(f"{inspection['duplicate_rows']} fully duplicated row(s) detected.")
    if outliers["total_outlier_rows"]:
        issues.append(f"{outliers['total_outlier_rows']} row(s) contain at least one statistical outlier (IQR method); review before use.")
    empty_columns = [col for col in df.columns if df[col].isna().all()]
    if empty_columns:
        issues.append(f"Empty column(s): {', '.join(map(str, empty_columns))}.")
    if not issues:
        issues.append("No data quality issues detected by automated checks.")

    score = 100.0
    score -= min(40.0, inspection["missing_pct"] * 2.0)
    if inspection["duplicate_rows"]:
        score -= 15.0
    if outliers["total_outlier_rows"]:
        score -= 10.0
    if empty_columns:
        score -= 5.0
    score = max(0.0, round(score, 1))

    return {
        "table": table_name,
        "rows": inspection["rows"],
        "columns": inspection["columns"],
        "missing_cells": inspection["missing_cells"],
        "missing_pct": inspection["missing_pct"],
        "duplicate_rows": inspection["duplicate_rows"],
        "outlier_rows": outliers["total_outlier_rows"],
        "quality_score": score,
        "issues": issues,
        "missing": inspection["missing"],
        "outliers": outliers,
        "descriptive": descriptive_statistics(df),
    }


# ---------------------------------------------------------------------------
# Import validation
# ---------------------------------------------------------------------------
def _normalise_columns(df: pd.DataFrame) -> pd.DataFrame:
    work = df.copy()
    work.columns = [str(column).strip().lower().replace(" ", "_").replace("-", "_") for column in work.columns]
    return work


def _coerce_column(series: pd.Series, dtype: str) -> pd.Series:
    if dtype == "str":
        return series.astype("string").str.strip()
    if dtype == "int":
        return pd.to_numeric(series, errors="coerce").round().astype("Float64")
    if dtype == "float":
        return pd.to_numeric(series, errors="coerce").astype("Float64")
    if dtype == "date":
        return pd.to_datetime(series, errors="coerce")
    if dtype == "bool":
        mapping = {"true": True, "1": True, "yes": True, "y": True, "false": False, "0": False, "no": False, "n": False}
        return series.astype("string").str.strip().str.lower().map(mapping).astype("boolean")
    return series


def validate_import(df: pd.DataFrame, table_name: str, engine: Engine | None = None) -> ValidationResult:
    """Validate an uploaded DataFrame against the schema for ``table_name``."""
    if table_name not in IMPORT_SCHEMAS:
        return ValidationResult(table=table_name, valid=False, errors=[f"Unsupported import type: {table_name}"])
    schema = IMPORT_SCHEMAS[table_name]
    work = _normalise_columns(df)
    errors: list[str] = []
    warnings: list[str] = []
    row_count = int(len(work))
    missing_summary = pd.DataFrame({
        "column": work.columns,
        "missing": [int(v) for v in work.isna().sum().values],
        "missing_pct": [round(float(v) * 100, 2) for v in work.isna().mean().values],
    }) if len(work.columns) else pd.DataFrame(columns=["column", "missing", "missing_pct"])

    required = [name for name, spec in schema["columns"].items() if spec.get("required")]
    missing_columns = [name for name in required if name not in work.columns]
    if missing_columns:
        errors.append("Missing required column(s): " + ", ".join(missing_columns))
        return ValidationResult(
            table=table_name, valid=False, errors=errors, warnings=warnings, normalized=pd.DataFrame(),
            row_count=row_count, missing_summary=missing_summary, preview=work.head(10),
        )
    if row_count == 0:
        errors.append("The file contains no data rows.")
        return ValidationResult(table=table_name, valid=False, errors=errors, warnings=warnings, normalized=pd.DataFrame(), row_count=0)

    unexpected = [column for column in work.columns if column not in schema["columns"]]
    if unexpected:
        warnings.append("Unexpected column(s) will be ignored: " + ", ".join(unexpected))

    normalized = pd.DataFrame(index=work.index)
    invalid_mask = pd.Series(False, index=work.index)
    for column, spec in schema["columns"].items():
        dtype = spec["type"]
        if column not in work.columns:
            normalized[column] = pd.Series([pd.NA] * len(work), index=work.index)
            if spec.get("required"):
                errors.append(f"Missing required column '{column}'.")
                invalid_mask[:] = True
            continue
        raw = work[column]
        coerced = _coerce_column(raw, dtype)
        normalized[column] = coerced
        if spec.get("required"):
            if dtype == "str":
                bad = coerced.isna() | (coerced.astype("string").str.len().fillna(0) == 0)
            elif dtype == "date":
                bad = coerced.isna()
            elif dtype == "bool":
                bad = coerced.isna()
            else:
                bad = coerced.isna()
            bad = bad.fillna(True)
            if bad.any():
                rows = list(work.index[bad][:8])
                row_labels = ", ".join(str(int(i) + 2) for i in rows)
                errors.append(f"Column '{column}': {int(bad.sum())} row(s) missing or invalid (file row(s) {row_labels}{', ...' if int(bad.sum()) > 8 else ''}).")
                invalid_mask = invalid_mask | bad
        else:
            if dtype == "float":
                normalized[column] = coerced.fillna(0.0)
            elif dtype == "int":
                normalized[column] = coerced
            elif dtype == "bool":
                normalized[column] = coerced.fillna(True)
            elif dtype == "date":
                normalized[column] = coerced
            else:
                normalized[column] = coerced.fillna("")
        if dtype in ("int", "float") and coerced.isna().any() and spec.get("required"):
            pass

    # Additional semantic checks
    if "quantity" in normalized.columns:
        qty = pd.to_numeric(normalized["quantity"], errors="coerce")
        bad_qty = qty.notna() & (qty <= 0)
        if bad_qty.any():
            errors.append(f"Column 'quantity': {int(bad_qty.sum())} row(s) must be greater than zero.")
            invalid_mask = invalid_mask | bad_qty.fillna(False)
    for money_col in ("unit_price", "unit_cost", "amount", "salary", "unit_cost"):
        if money_col in normalized.columns:
            values = pd.to_numeric(normalized[money_col], errors="coerce")
            bad = values.notna() & (values < 0)
            if bad.any():
                errors.append(f"Column '{money_col}': {int(bad.sum())} row(s) must not be negative.")
                invalid_mask = invalid_mask | bad.fillna(False)
    if "discount_pct" in normalized.columns:
        discount = pd.to_numeric(normalized["discount_pct"], errors="coerce")
        bad = discount.notna() & ((discount < 0) | (discount > 100))
        if bad.any():
            errors.append(f"Column 'discount_pct': {int(bad.sum())} row(s) must be between 0 and 100.")
            invalid_mask = invalid_mask | bad.fillna(False)
    if "status" in normalized.columns and table_name in ("sales_orders", "purchase_orders"):
        allowed = {"Completed", "Shipped", "Pending", "Cancelled"} if table_name == "sales_orders" else {"Pending", "Approved", "Received", "Delayed", "Cancelled"}
        status = normalized["status"].astype("string").fillna("")
        bad = (status != "") & (~status.isin(allowed))
        if bad.any():
            warnings.append(f"Column 'status': {int(bad.sum())} unrecognised value(s) will be kept as provided.")
    if "status" in normalized.columns and table_name == "employees":
        status = normalized["status"].astype("string").fillna("Active")
        normalized["status"] = status.replace({"": "Active"})

    # Duplicate detection on the natural key
    unique_key = schema.get("unique_key", [])
    duplicates = 0
    if unique_key and all(col in normalized.columns for col in unique_key):
        dup_mask = normalized.duplicated(subset=unique_key, keep="first")
        duplicates = int(dup_mask.sum())
        if duplicates:
            warnings.append(f"{duplicates} duplicate row(s) based on {', '.join(unique_key)} will be skipped.")
            normalized = normalized[~dup_mask].reset_index(drop=True)
            invalid_mask = invalid_mask[~dup_mask].reset_index(drop=True)

    # Foreign key validation against the live database
    foreign_keys = schema.get("foreign_keys", {})
    if foreign_keys:
        eng = engine or get_engine()
        session = create_session(eng)
        try:
            for column, target_table in foreign_keys.items():
                if column not in normalized.columns:
                    continue
                values = pd.to_numeric(normalized[column], errors="coerce")
                present = values.dropna().astype(int).unique().tolist()
                if not present:
                    continue
                model = FK_MODELS[target_table]
                existing = set(session.scalars(select(model.id).where(model.id.in_(present))).all())
                missing_ids = sorted(set(present) - existing)
                if missing_ids:
                    bad = values.isin(missing_ids).fillna(False)
                    errors.append(
                        f"Column '{column}': {int(bad.sum())} row(s) reference non-existent {target_table}.id value(s): {missing_ids[:10]}."
                    )
                    invalid_mask = invalid_mask | bad
        finally:
            session.close()

    invalid_rows = int(invalid_mask.sum()) if len(invalid_mask) else 0
    preview = normalized.head(10)
    return ValidationResult(
        table=table_name,
        valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        normalized=normalized.reset_index(drop=True),
        row_count=row_count,
        invalid_rows=invalid_rows,
        duplicate_rows=duplicates,
        missing_summary=missing_summary,
        preview=preview,
    )


# ---------------------------------------------------------------------------
# Import execution
# ---------------------------------------------------------------------------
def _py(value: Any) -> Any:
    """Convert pandas/numpy scalars to native Python types (NaN -> None)."""
    if value is None:
        return None
    if isinstance(value, float) and np.isnan(value):
        return None
    if value is pd.NA or value is pd.NaT:
        return None
    if isinstance(value, pd.Timestamp):
        return value.date()
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        if np.isnan(value):
            return None
        return float(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, float) and value != value:
        return None
    return value


def _int_or_none(value: Any) -> int | None:
    value = _py(value)
    if value is None or value == "":
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


def import_dataframe(df: pd.DataFrame, table_name: str, engine: Engine | None = None) -> ImportResult:
    """Validate and import rows into the database, skipping existing natural keys."""
    eng = engine or get_engine()
    validation = validate_import(df, table_name, eng)
    if not validation.valid:
        return ImportResult(table=table_name, inserted=0, skipped=0, errors=validation.errors, message="Import blocked: validation errors must be fixed first.")
    data = validation.normalized
    session = create_session(eng)
    inserted = 0
    skipped = 0
    try:
        if table_name == "customers":
            existing = set(session.scalars(select(Customer.name)).all())
            for row in data.to_dict(orient="records"):
                if row["name"] in existing:
                    skipped += 1
                    continue
                session.add(Customer(
                    name=str(row["name"]), industry=str(row["industry"]), region=str(row["region"]),
                    country=str(row["country"]), email=_py(row.get("email")) or None, phone=_py(row.get("phone")) or None,
                    credit_limit=float(_py(row.get("credit_limit")) or 0.0),
                ))
                existing.add(row["name"])
                inserted += 1
        elif table_name == "suppliers":
            existing = set(session.scalars(select(Supplier.name)).all())
            for row in data.to_dict(orient="records"):
                if row["name"] in existing:
                    skipped += 1
                    continue
                rating = _py(row.get("rating"))
                session.add(Supplier(
                    name=str(row["name"]), contact_name=_py(row.get("contact_name")) or None,
                    email=_py(row.get("email")) or None, phone=_py(row.get("phone")) or None,
                    country=str(row["country"]), category=str(row["category"]),
                    rating=float(rating) if rating is not None else 3.0,
                    payment_terms=_py(row.get("payment_terms")) or "Net 30",
                ))
                existing.add(row["name"])
                inserted += 1
        elif table_name == "products":
            existing = set(session.scalars(select(Product.sku)).all())
            for row in data.to_dict(orient="records"):
                if row["sku"] in existing:
                    skipped += 1
                    continue
                session.add(Product(
                    sku=str(row["sku"]), name=str(row["name"]), category=str(row["category"]),
                    unit_cost=float(row["unit_cost"]), unit_price=float(row["unit_price"]),
                    supplier_id=_int_or_none(row.get("supplier_id")),
                    is_active=bool(_py(row.get("is_active")) if _py(row.get("is_active")) is not None else True),
                ))
                existing.add(row["sku"])
                inserted += 1
        elif table_name == "employees":
            existing = set(session.scalars(select(Employee.employee_code)).all())
            for row in data.to_dict(orient="records"):
                if row["employee_code"] in existing:
                    skipped += 1
                    continue
                status = _py(row.get("status")) or "Active"
                session.add(Employee(
                    employee_code=str(row["employee_code"]), full_name=str(row["full_name"]),
                    email=str(row["email"]), department_id=int(row["department_id"]),
                    position=str(row["position"]), hire_date=_py(row["hire_date"]),
                    salary=float(row["salary"]), status=str(status),
                    gender=_py(row.get("gender")) or None, manager_id=None, phone=_py(row.get("phone")) or None,
                ))
                existing.add(row["employee_code"])
                inserted += 1
        elif table_name == "expenses":
            existing = {
                (str(d), str(c), round(float(a), 2), str(desc))
                for d, c, a, desc in session.execute(select(Expense.expense_date, Expense.category, Expense.amount, Expense.description)).all()
            }
            for row in data.to_dict(orient="records"):
                key = (str(_py(row["expense_date"])), str(row["category"]), round(float(row["amount"]), 2), str(row["description"]))
                if key in existing:
                    skipped += 1
                    continue
                session.add(Expense(
                    expense_date=_py(row["expense_date"]), category=str(row["category"]),
                    description=str(row["description"]), amount=float(row["amount"]),
                    department_id=_int_or_none(row.get("department_id")), vendor=_py(row.get("vendor")) or None,
                ))
                existing.add(key)
                inserted += 1
        elif table_name == "sales_orders":
            existing_orders = set(session.scalars(select(SalesOrder.order_number)).all())
            skipped_orders: set[str] = set()
            for order_number, group in data.groupby("order_number", sort=False):
                order_number = str(order_number)
                if order_number in existing_orders:
                    skipped += 1
                    skipped_orders.add(order_number)
                    continue
                first = group.iloc[0]
                order = SalesOrder(
                    order_number=order_number,
                    customer_id=int(first["customer_id"]),
                    order_date=_py(first["order_date"]),
                    region=str(first["region"]),
                    status=str(_py(first.get("status")) or "Completed"),
                    sales_rep_id=_int_or_none(first.get("sales_rep_id")),
                    payment_terms=str(_py(first.get("payment_terms")) or "Net 30"),
                    notes="Imported from CSV",
                )
                session.add(order)
                session.flush()
                for row in group.to_dict(orient="records"):
                    quantity = int(row["quantity"])
                    unit_price = float(row["unit_price"])
                    discount = float(_py(row.get("discount_pct")) or 0.0)
                    session.add(SalesOrderItem(
                        order_id=order.id, product_id=int(row["product_id"]), quantity=quantity,
                        unit_price=unit_price, discount_pct=discount,
                        line_total=round(quantity * unit_price * (1 - discount / 100.0), 2),
                    ))
                existing_orders.add(order_number)
                inserted += 1
        elif table_name == "purchase_orders":
            existing_pos = set(session.scalars(select(PurchaseOrder.po_number)).all())
            for po_number, group in data.groupby("po_number", sort=False):
                po_number = str(po_number)
                if po_number in existing_pos:
                    skipped += 1
                    continue
                first = group.iloc[0]
                total = 0.0
                items: list[PurchaseOrderItem] = []
                for row in group.to_dict(orient="records"):
                    quantity = int(row["quantity"])
                    unit_cost = float(row["unit_cost"])
                    line_total = round(quantity * unit_cost, 2)
                    total += line_total
                    items.append(PurchaseOrderItem(
                        product_id=int(row["product_id"]), quantity=quantity,
                        unit_cost=unit_cost, line_total=line_total,
                    ))
                order = PurchaseOrder(
                    po_number=po_number, supplier_id=int(first["supplier_id"]),
                    order_date=_py(first["order_date"]), expected_delivery_date=_py(first["expected_delivery_date"]),
                    actual_delivery_date=_py(first.get("actual_delivery_date")) if _py(first.get("actual_delivery_date")) not in (None, "") else None,
                    status=str(_py(first.get("status")) or "Pending"), total_amount=round(total, 2),
                    created_by=str(_py(first.get("created_by")) or "CSV Import"), notes="Imported from CSV",
                )
                order.items = items
                session.add(order)
                existing_pos.add(po_number)
                inserted += 1
        else:
            return ImportResult(table=table_name, inserted=0, skipped=0, errors=[f"Unsupported import type: {table_name}"], message="Unsupported import type.")
        session.commit()
    except Exception as exc:  # pragma: no cover - defensive
        session.rollback()
        return ImportResult(table=table_name, inserted=0, skipped=0, errors=[str(exc)], message="Import failed and was rolled back.")
    finally:
        session.close()

    unit = "order(s)" if table_name in ("sales_orders", "purchase_orders") else "record(s)"
    message = f"Imported {inserted} {unit}; skipped {skipped} existing or duplicate {unit}."
    if validation.warnings:
        message += " " + " ".join(validation.warnings)
    return ImportResult(table=table_name, inserted=inserted, skipped=skipped, errors=[], message=message)


def sample_template(table_name: str) -> str:
    """Return a CSV template (header + sample rows) for an import type."""
    schema = IMPORT_SCHEMAS[table_name]
    frame = pd.DataFrame(schema["template"], columns=list(schema["columns"].keys()))
    return frame.to_csv(index=False)
