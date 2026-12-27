"""Report generation tests: executive summary, PDF, CSV/Markdown exports."""
from __future__ import annotations

import io

import pandas as pd
import pytest

from src.business_intelligence import BusinessIntelligence
from src.report_generator import (
    DEPARTMENTS,
    build_pdf_report,
    department_overview,
    department_tables,
    export_csv,
    export_markdown,
    generate_executive_summary,
    kpi_rows,
    kpi_table,
    save_pdf_report,
)


def test_executive_summary_contains_verified_numbers(validation_bi):
    summary = generate_executive_summary(validation_bi, include_recommendations=True)
    assert summary.startswith("# Executive Summary")
    assert "$820" in summary
    assert "$40" in summary
    assert "Product B" in summary
    assert "North America" in summary
    assert "Recommended actions" in summary
    assert "Restock Product B" in summary
    assert "synthetic" in summary.lower()
    assert "Performance at a glance" in summary


def test_executive_summary_without_recommendations(validation_bi):
    summary = generate_executive_summary(validation_bi, include_recommendations=False)
    assert "Restock Product B" not in summary
    assert "No recommendations were generated" in summary


def test_kpi_rows_and_table(validation_bi):
    for department in DEPARTMENTS:
        rows = kpi_rows(validation_bi, department)
        assert rows, department
        assert all(isinstance(label, str) and isinstance(value, str) for label, value in rows)

    table = kpi_table(validation_bi, "Executive")
    assert list(table.columns) == ["Metric", "Value"]
    values = dict(zip(table["Metric"], table["Value"]))
    assert values["Total revenue"] == "$820"
    assert values["Total orders"] == "3"
    assert values["Total employees"] == "3"
    assert values["Net profit"] == "$40"
    assert values["Inventory value (cost)"] == "$1,250"
    assert values["Purchase value"] == "$730"
    assert values["Attendance rate"] == "75.0%"


def test_department_tables(validation_bi):
    for department in DEPARTMENTS:
        tables = department_tables(validation_bi, department)
        assert tables, department
        for name, frame in tables.items():
            assert isinstance(frame, pd.DataFrame), name

    finance = department_tables(validation_bi, "Finance")
    assert {"Monthly profit and loss", "Operating expenses by category", "Receivables aging", "Outstanding invoices"} <= set(finance)
    assert len(finance["Outstanding invoices"]) == 1

    executive = department_tables(validation_bi, "Executive")
    assert {"Monthly profit and loss", "Top products", "Revenue by region", "Supplier performance", "Business alerts"} <= set(executive)

    procurement = department_tables(validation_bi, "Procurement")
    assert len(procurement["Delayed purchase orders"]) == 1
    assert len(procurement["Pending purchase orders"]) == 1

    hr = department_tables(validation_bi, "Human Resources")
    assert len(hr["Employee directory"]) == 3


def test_department_overviews(validation_bi):
    assert "820" in department_overview(validation_bi, "Sales")
    assert "1,250" in department_overview(validation_bi, "Inventory")
    assert "$40" in department_overview(validation_bi, "Finance")
    assert "3 people" in department_overview(validation_bi, "Human Resources")
    assert "730" in department_overview(validation_bi, "Procurement")


def test_csv_and_markdown_exports():
    frame = pd.DataFrame({"product": ["A", "B"], "revenue": [10.5, 20.0]})
    data = export_csv(frame)
    assert data.startswith(b"\xef\xbb\xbf")
    parsed = pd.read_csv(io.BytesIO(data))
    assert parsed["product"].tolist() == ["A", "B"]
    assert parsed["revenue"].tolist() == [10.5, 20.0]
    assert export_csv(None) == b"\xef\xbb\xbf\n"
    assert export_markdown("# Title") == b"# Title"


@pytest.mark.parametrize("department", DEPARTMENTS)
def test_pdf_report_generates_for_every_department(validation_bi, department):
    pdf = build_pdf_report(validation_bi, department, include_recommendations=True, include_charts=False)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 5_000
    assert pdf.count(b"/Type /Page") >= 1


def test_pdf_report_with_charts(validation_bi):
    pdf = build_pdf_report(validation_bi, "Executive", title="Validation Executive Review", include_recommendations=True, include_charts=True)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 20_000
    assert pdf.count(b"/Type /Page") >= 3


def test_pdf_report_for_full_dataset(full_engine):
    bi = BusinessIntelligence(full_engine)
    pdf = build_pdf_report(bi, "Finance", include_recommendations=True, include_charts=True)
    assert pdf[:5] == b"%PDF-"
    assert len(pdf) > 100_000
    assert pdf.count(b"/Type /Page") >= 4


def test_fmt_kpi_growth_integers_and_lead_time():
    from src.report_generator import _fmt_kpi

    assert _fmt_kpi("Revenue growth vs prior 12m", 7.2) == "+7.2%"
    assert _fmt_kpi("Revenue growth vs prior 12m", -3.45) == "-3.5%"
    assert _fmt_kpi("Total orders", 13673) == "13,673"
    assert _fmt_kpi("Average lead time", 18.2) == "18.2 days"
    assert _fmt_kpi("Total revenue", 48174579) == "$48,174,579"


def test_save_pdf_report(tmp_path, monkeypatch):
    monkeypatch.setenv("DATA_DIR", str(tmp_path))
    payload = b"%PDF-1.4\n% test report"
    path = save_pdf_report(payload, "unit_test_report.pdf")
    assert path.exists()
    assert path.read_bytes() == payload
    assert path.parent.name == "reports"
