"""Reusable, parameterised read-only queries that feed analytics and the UI.

Every function returns a pandas DataFrame (or plain Python structure) built
from actual database records. Queries are static SQL with bound parameters;
no user-supplied SQL is ever executed.
"""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
from typing import Any

import pandas as pd
from sqlalchemy.engine import Engine

from config.settings import settings
from database.connection import get_engine, read_sql, scalar

DATE_COLUMNS = {
    "order_date",
    "invoice_date",
    "due_date",
    "expense_date",
    "payment_date",
    "transaction_date",
    "hire_date",
    "date",
    "movement_date",
    "expected_delivery_date",
    "actual_delivery_date",
    "opened_date",
    "closed_date",
    "last_restocked_at",
}


def _iso(value: Any) -> str | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value.date().isoformat()
    if isinstance(value, date):
        return value.isoformat()
    return str(value)


def _date_clause(column: str, start: Any, end: Any, params: dict, prefix: str = "") -> str:
    clauses = []
    if start is not None:
        params[f"{prefix}start"] = _iso(start)
        clauses.append(f"{column} >= :{prefix}start")
    if end is not None:
        params[f"{prefix}end"] = _iso(end)
        clauses.append(f"{column} <= :{prefix}end")
    return (" AND " + " AND ".join(clauses)) if clauses else ""


def _parse_dates(df: pd.DataFrame) -> pd.DataFrame:
    for column in df.columns:
        if column in DATE_COLUMNS:
            df[column] = pd.to_datetime(df[column], errors="coerce")
    return df


def _query(sql: str, params: dict | None = None, engine: Engine | None = None) -> pd.DataFrame:
    df = read_sql(sql, params or {}, engine or get_engine())
    return _parse_dates(df)


# --------------------------------------------------------------------------- Sales
SALES_SELECT = """
SELECT
    so.id                AS order_id,
    so.order_number      AS order_number,
    so.order_date        AS order_date,
    so.status            AS status,
    so.region            AS region,
    so.payment_terms     AS payment_terms,
    c.id                 AS customer_id,
    c.name               AS customer_name,
    c.industry           AS industry,
    soi.id               AS item_id,
    soi.product_id       AS product_id,
    p.sku                AS sku,
    p.name               AS product_name,
    p.category           AS category,
    soi.quantity         AS quantity,
    soi.unit_price       AS unit_price,
    soi.discount_pct     AS discount_pct,
    soi.line_total       AS line_total,
    p.unit_cost          AS unit_cost,
    ROUND(soi.quantity * p.unit_cost, 2) AS cogs,
    so.sales_rep_id      AS sales_rep_id
FROM sales_order_items soi
JOIN sales_orders so   ON so.id = soi.order_id
JOIN products p        ON p.id = soi.product_id
JOIN customers c       ON c.id = so.customer_id
"""


def get_sales(start: Any = None, end: Any = None, engine: Engine | None = None) -> pd.DataFrame:
    params: dict[str, Any] = {}
    sql = SALES_SELECT + " WHERE 1=1" + _date_clause("so.order_date", start, end, params)
    sql += " ORDER BY so.order_date, so.id"
    return _query(sql, params, engine)


def get_customers(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT c.id, c.name, c.industry, c.region, c.country, c.email, c.phone,
           c.credit_limit, c.created_at,
           COUNT(DISTINCT so.id) AS order_count,
           ROUND(COALESCE(SUM(CASE WHEN so.status != 'Cancelled' THEN 1 ELSE 0 END), 0), 2) AS valid_orders
    FROM customers c
    LEFT JOIN sales_orders so ON so.customer_id = c.id
    GROUP BY c.id
    ORDER BY c.name
    """
    df = _query(sql, engine=engine)
    if not df.empty:
        df["order_count"] = pd.to_numeric(df["order_count"], errors="coerce").fillna(0).astype(int)
    return df


def get_products(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT p.id, p.sku, p.name, p.category, p.unit_cost, p.unit_price,
           ROUND((p.unit_price - p.unit_cost) / NULLIF(p.unit_price, 0) * 100, 2) AS margin_pct,
           p.supplier_id, s.name AS supplier_name, p.is_active, p.created_at
    FROM products p
    LEFT JOIN suppliers s ON s.id = p.supplier_id
    ORDER BY p.category, p.name
    """
    return _query(sql, engine=engine)


# ----------------------------------------------------------------------- Inventory
def get_inventory(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT
        i.id,
        i.product_id,
        p.sku,
        p.name AS product_name,
        p.category,
        i.warehouse_id,
        w.name AS warehouse_name,
        w.city AS warehouse_city,
        i.quantity_on_hand,
        i.reorder_level,
        i.max_stock_level,
        i.last_restocked_at,
        p.unit_cost,
        p.unit_price,
        ROUND(i.quantity_on_hand * p.unit_cost, 2) AS stock_value,
        ROUND(i.quantity_on_hand * p.unit_price, 2) AS retail_value,
        CASE
            WHEN i.quantity_on_hand <= 0 THEN 'Out of Stock'
            WHEN i.quantity_on_hand <= i.reorder_level THEN 'Low Stock'
            ELSE 'Healthy'
        END AS stock_status
    FROM inventory i
    JOIN products p ON p.id = i.product_id
    JOIN warehouses w ON w.id = i.warehouse_id
    ORDER BY p.name, w.name
    """
    return _query(sql, engine=engine)


def get_warehouses(engine: Engine | None = None) -> pd.DataFrame:
    return _query("SELECT * FROM warehouses ORDER BY name", engine=engine)


def get_stock_movements(limit: int | None = None, engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT sm.id, sm.movement_date, sm.movement_type, sm.quantity, sm.reference, sm.notes,
           p.sku, p.name AS product_name, p.category,
           w.name AS warehouse_name, sm.product_id, sm.warehouse_id
    FROM stock_movements sm
    JOIN products p ON p.id = sm.product_id
    JOIN warehouses w ON w.id = sm.warehouse_id
    ORDER BY sm.movement_date DESC, sm.id DESC
    """
    params: dict[str, Any] = {}
    if limit is not None:
        sql += " LIMIT :limit"
        params["limit"] = int(limit)
    return _query(sql, params, engine)


# ------------------------------------------------------------------------- Finance
def get_expenses(start: Any = None, end: Any = None, engine: Engine | None = None) -> pd.DataFrame:
    params: dict[str, Any] = {}
    sql = """
    SELECT e.id, e.expense_date, e.category, e.description, e.amount,
           e.department_id, d.name AS department_name, e.vendor
    FROM expenses e
    LEFT JOIN departments d ON d.id = e.department_id
    WHERE 1=1
    """ + _date_clause("e.expense_date", start, end, params) + " ORDER BY e.expense_date DESC"
    return _query(sql, params, engine)


def get_invoices(as_of: Any = None, engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT i.id, i.invoice_number, i.customer_id, c.name AS customer_name, c.region,
           i.order_id, i.invoice_date, i.due_date, i.amount, i.paid_amount,
           ROUND(i.amount - i.paid_amount, 2) AS balance, i.status
    FROM invoices i
    JOIN customers c ON c.id = i.customer_id
    ORDER BY i.invoice_date DESC
    """
    df = _query(sql, engine=engine)
    reference = pd.Timestamp(as_of or date.today()).normalize()
    if not df.empty:
        df["balance"] = df["balance"].clip(lower=0)
        overdue_days = (reference - df["due_date"]).dt.days.clip(lower=0)
        df["days_overdue"] = overdue_days.where((df["balance"] > 0) & (df["due_date"] < reference), 0)
        df["is_overdue"] = (df["balance"] > 0) & (df["due_date"] < reference)
    else:
        df["days_overdue"] = pd.Series(dtype="int64")
        df["is_overdue"] = pd.Series(dtype="bool")
    return df


def get_payments(start: Any = None, end: Any = None, engine: Engine | None = None) -> pd.DataFrame:
    params: dict[str, Any] = {}
    sql = """
    SELECT pay.id, pay.invoice_id, i.invoice_number, c.name AS customer_name,
           pay.payment_date, pay.amount, pay.method, pay.reference
    FROM payments pay
    JOIN invoices i ON i.id = pay.invoice_id
    JOIN customers c ON c.id = i.customer_id
    WHERE 1=1
    """ + _date_clause("pay.payment_date", start, end, params) + " ORDER BY pay.payment_date DESC"
    return _query(sql, params, engine)


def get_financial_transactions(limit: int | None = None, engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT id, transaction_date, transaction_type, category, amount,
           reference_type, reference_id, description
    FROM financial_transactions
    ORDER BY transaction_date DESC, id DESC
    """
    params: dict[str, Any] = {}
    if limit is not None:
        sql += " LIMIT :limit"
        params["limit"] = int(limit)
    return _query(sql, params, engine)


# ---------------------------------------------------------------------------- HR
def get_employees(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT e.id, e.employee_code, e.full_name, e.email, e.department_id,
           d.name AS department_name, e.position, e.hire_date, e.salary,
           e.status, e.gender, e.manager_id, e.phone
    FROM employees e
    JOIN departments d ON d.id = e.department_id
    ORDER BY e.full_name
    """
    return _query(sql, engine=engine)


def get_departments(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT d.id, d.name, d.cost_center, d.location, d.budget,
           COUNT(e.id) AS employee_count
    FROM departments d
    LEFT JOIN employees e ON e.department_id = d.id
    GROUP BY d.id
    ORDER BY d.name
    """
    return _query(sql, engine=engine)


def get_attendance(start: Any = None, end: Any = None, engine: Engine | None = None) -> pd.DataFrame:
    params: dict[str, Any] = {}
    sql = """
    SELECT a.id, a.employee_id, e.full_name AS employee_name, e.department_id,
           d.name AS department_name, a.date, a.status, a.hours_worked
    FROM attendance a
    JOIN employees e ON e.id = a.employee_id
    JOIN departments d ON d.id = e.department_id
    WHERE 1=1
    """ + _date_clause("a.date", start, end, params) + " ORDER BY a.date DESC"
    return _query(sql, params, engine)


def get_recruitment(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT r.id, r.job_title, r.department_id, d.name AS department_name,
           r.opened_date, r.closed_date, r.status, r.candidates_applied,
           r.interviews, r.offers_made, r.hired_employee_id, r.recruiter, r.budget
    FROM recruitment r
    JOIN departments d ON d.id = r.department_id
    ORDER BY r.opened_date DESC
    """
    return _query(sql, engine=engine)


# --------------------------------------------------------------------- Procurement
def get_suppliers(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT s.id, s.name, s.contact_name, s.email, s.phone, s.country,
           s.category, s.rating, s.payment_terms, s.created_at,
           COUNT(p.id) AS product_count
    FROM suppliers s
    LEFT JOIN products p ON p.supplier_id = s.id
    GROUP BY s.id
    ORDER BY s.name
    """
    return _query(sql, engine=engine)


def get_purchase_orders(start: Any = None, end: Any = None, engine: Engine | None = None) -> pd.DataFrame:
    params: dict[str, Any] = {}
    sql = """
    SELECT po.id AS po_id, po.po_number, po.supplier_id, s.name AS supplier_name,
           s.rating AS supplier_rating, s.category AS supplier_category,
           po.order_date, po.expected_delivery_date, po.actual_delivery_date,
           po.status, po.total_amount, po.created_by, po.notes
    FROM purchase_orders po
    JOIN suppliers s ON s.id = po.supplier_id
    WHERE 1=1
    """ + _date_clause("po.order_date", start, end, params) + " ORDER BY po.order_date DESC"
    return _query(sql, params, engine)


def get_purchase_order_items(engine: Engine | None = None) -> pd.DataFrame:
    sql = """
    SELECT poi.id, poi.purchase_order_id AS po_id, po.po_number, poi.product_id,
           p.name AS product_name, p.category, poi.quantity, poi.unit_cost,
           poi.line_total
    FROM purchase_order_items poi
    JOIN purchase_orders po ON po.id = poi.purchase_order_id
    JOIN products p ON p.id = poi.product_id
    ORDER BY po.order_date DESC
    """
    return _query(sql, engine=engine)


# -------------------------------------------------------------------------- Misc
def get_data_bounds(engine: Engine | None = None) -> tuple[date | None, date | None]:
    eng = engine or get_engine()
    df = read_sql(
        "SELECT MIN(order_date) AS min_date, MAX(order_date) AS max_date FROM sales_orders",
        engine=eng,
    )
    if df.empty or pd.isna(df.loc[0, "min_date"]) or pd.isna(df.loc[0, "max_date"]):
        return None, None
    min_date = pd.to_datetime(df.loc[0, "min_date"]).date()
    max_date = pd.to_datetime(df.loc[0, "max_date"]).date()
    return min_date, max_date


def get_table_counts(engine: Engine | None = None) -> dict[str, int]:
    eng = engine or get_engine()
    tables = [
        "users",
        "customers",
        "suppliers",
        "departments",
        "warehouses",
        "products",
        "employees",
        "sales_orders",
        "sales_order_items",
        "inventory",
        "stock_movements",
        "expenses",
        "invoices",
        "payments",
        "financial_transactions",
        "attendance",
        "recruitment",
        "purchase_orders",
        "purchase_order_items",
    ]
    counts: dict[str, int] = {}
    with eng.connect() as conn:
        for table in tables:
            try:
                counts[table] = int(conn.exec_driver_sql(f'SELECT COUNT(*) FROM "{table}"').scalar() or 0)
            except Exception:
                counts[table] = 0
    return counts


def get_database_summary(engine: Engine | None = None) -> dict[str, Any]:
    eng = engine or get_engine()
    counts = get_table_counts(eng)
    min_date, max_date = get_data_bounds(eng)
    db_file: Path | None = settings.db_path
    size_mb = round(db_file.stat().st_size / (1024 * 1024), 2) if db_file and db_file.exists() else None
    return {
        "url": str(eng.url),
        "dialect": eng.dialect.name,
        "file_size_mb": size_mb,
        "tables": counts,
        "total_records": int(sum(counts.values())),
        "data_start": min_date.isoformat() if min_date else None,
        "data_end": max_date.isoformat() if max_date else None,
    }


def get_integrity_checks(engine: Engine | None = None) -> list[dict[str, Any]]:
    """Run referential and consistency checks across core ERP tables."""
    eng = engine or get_engine()
    checks: list[tuple[str, str]] = [
        ("Sales orders without line items", "SELECT COUNT(*) FROM sales_orders so WHERE NOT EXISTS (SELECT 1 FROM sales_order_items i WHERE i.order_id = so.id)"),
        ("Sales items referencing a missing order", "SELECT COUNT(*) FROM sales_order_items i LEFT JOIN sales_orders so ON so.id = i.order_id WHERE so.id IS NULL"),
        ("Invoices referencing a missing customer", "SELECT COUNT(*) FROM invoices i LEFT JOIN customers c ON c.id = i.customer_id WHERE c.id IS NULL"),
        ("Payments referencing a missing invoice", "SELECT COUNT(*) FROM payments p LEFT JOIN invoices i ON i.id = p.invoice_id WHERE i.id IS NULL"),
        ("Purchase orders without line items", "SELECT COUNT(*) FROM purchase_orders po WHERE NOT EXISTS (SELECT 1 FROM purchase_order_items i WHERE i.purchase_order_id = po.id)"),
        ("Employees without a valid department", "SELECT COUNT(*) FROM employees e LEFT JOIN departments d ON d.id = e.department_id WHERE d.id IS NULL"),
        ("Inventory rows with negative quantity", "SELECT COUNT(*) FROM inventory WHERE quantity_on_hand < 0"),
        ("Duplicate sales order numbers", "SELECT COUNT(*) FROM (SELECT order_number FROM sales_orders GROUP BY order_number HAVING COUNT(*) > 1)"),
        ("Duplicate invoice numbers", "SELECT COUNT(*) FROM (SELECT invoice_number FROM invoices GROUP BY invoice_number HAVING COUNT(*) > 1)"),
        ("Payments exceeding invoice amount", "SELECT COUNT(*) FROM (SELECT p.invoice_id, SUM(p.amount) AS total, i.amount FROM payments p JOIN invoices i ON i.id = p.invoice_id GROUP BY p.invoice_id HAVING SUM(p.amount) > i.amount + 0.01)"),
    ]
    results: list[dict[str, Any]] = []
    with eng.connect() as conn:
        for label, sql in checks:
            try:
                issues = int(conn.exec_driver_sql(sql).scalar() or 0)
                results.append({"check": label, "issues": issues, "status": "OK" if issues == 0 else "Review"})
            except Exception as exc:  # pragma: no cover - defensive
                results.append({"check": label, "issues": -1, "status": f"Error: {type(exc).__name__}"})
    return results
