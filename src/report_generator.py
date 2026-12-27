"""Business report generation: executive summaries, PDF reports and CSV exports."""
from __future__ import annotations

import io
import tempfile
from datetime import date
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.lib.utils import ImageReader
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from config.settings import settings
from src import analytics as an
from src.business_intelligence import BusinessIntelligence
from src.formatting import describe_period, money, number, pct

DEPARTMENTS = ["Executive", "Sales", "Inventory", "Finance", "Human Resources", "Procurement"]

DEPARTMENT_MODULES = {
    "Executive": None,
    "Sales": "Sales",
    "Inventory": "Inventory",
    "Finance": "Finance",
    "Human Resources": "HR",
    "Procurement": "Procurement",
}

INDIGO = colors.HexColor("#4F46E5")
DARK = colors.HexColor("#0F172A")
SLATE = colors.HexColor("#475569")
LIGHT = colors.HexColor("#F1F5F9")
BORDER = colors.HexColor("#E2E8F0")
GREEN = colors.HexColor("#059669")
AMBER = colors.HexColor("#D97706")
RED = colors.HexColor("#DC2626")


# ---------------------------------------------------------------------------
# Formatting helpers
# ---------------------------------------------------------------------------
def export_csv(df: pd.DataFrame) -> bytes:
    """Serialise a DataFrame to CSV bytes (UTF-8 with BOM for Excel compatibility)."""
    if df is None:
        df = pd.DataFrame()
    return df.to_csv(index=False).encode("utf-8-sig")


def export_markdown(text: str) -> bytes:
    return (text or "").encode("utf-8")


def _fmt_kpi(key: str, value: Any) -> str:
    if value is None:
        return "n/a"
    lc = key.lower()
    if isinstance(value, str):
        return value
    if "growth" in lc:
        return pct(value, signed=True)
    if any(token in lc for token in ("pct", "rate", "margin")) or lc.endswith("_rate"):
        return pct(value)
    if "turnover" in lc:
        return f"{float(value):.2f}x"
    if "days" in lc or "lead time" in lc:
        return f"{float(value):.1f} days"
    if any(token in lc for token in ("revenue", "profit", "value", "amount", "salary", "payroll", "outstanding", "overdue", "opex", "cogs", "aov", "spend", "receivables")):
        return money(value)
    if isinstance(value, bool):
        return "Yes" if value else "No"
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        return f"{value:,.2f}" if not value.is_integer() else f"{value:,.0f}"
    return str(value)


def kpi_rows(bi: BusinessIntelligence, department: str = "Executive") -> list[tuple[str, str]]:
    k = bi.all_kpis()
    sales, inv, fin, hr, proc = k["sales"], k["inventory"], k["finance"], k["hr"], k["procurement"]
    if department == "Sales":
        rows = [
            ("Total revenue", sales["revenue"]), ("Total orders", sales["orders"]), ("Units sold", sales["units"]),
            ("Average order value", sales["aov"]), ("Gross profit", sales["gross_profit"]),
            ("Gross margin", sales["gross_margin_pct"]), ("Revenue growth vs prior 12m", sales["growth_pct"]),
            ("Best-selling product", sales["best_product"] or "n/a"), ("Best-performing region", sales["best_region"] or "n/a"),
            ("Average discount", sales["avg_discount_pct"]),
        ]
    elif department == "Inventory":
        rows = [
            ("Total stock units", inv["total_units"]), ("Active SKUs", inv["total_skus"]),
            ("Warehouse locations", inv["locations"]), ("Inventory value (cost)", inv["inventory_value"]),
            ("Inventory value (retail)", inv["retail_value"]), ("Potential margin", inv["potential_margin"]),
            ("Low-stock products", inv["low_stock_products"]), ("Out-of-stock products", inv["out_of_stock_products"]),
            ("Stock turnover", inv["stock_turnover"]),
        ]
    elif department == "Finance":
        rows = [
            ("Total revenue", fin["revenue"]), ("Cost of goods sold", fin["cogs"]),
            ("Gross profit", fin["gross_profit"]), ("Gross margin", fin["gross_margin_pct"]),
            ("Operating expenses", fin["opex"]), ("Net profit", fin["net_profit"]),
            ("Net profit margin", fin["net_margin_pct"]), ("Outstanding receivables", fin["outstanding"]),
            ("Overdue receivables", fin["overdue_amount"]), ("Collection rate", fin["collection_rate_pct"]),
        ]
    elif department == "Human Resources":
        rows = [
            ("Total employees", hr["total_employees"]), ("Active employees", hr["active_employees"]),
            ("On leave", hr["on_leave"]), ("Departments", hr["departments"]),
            ("Average salary", hr["avg_salary"]), ("Median salary", hr["median_salary"]),
            ("Monthly payroll", hr["monthly_payroll"]), ("Attendance rate", hr["attendance_rate"]),
            ("Open positions", hr["open_positions"]), ("New hires (last 12 months)", hr["new_hires_12m"]),
        ]
    elif department == "Procurement":
        rows = [
            ("Total purchase value", proc["total_purchase_value"]), ("Purchase orders", proc["po_count"]),
            ("Received orders", proc["received_count"]), ("Pending orders", proc["pending_count"]),
            ("Delayed orders", proc["delayed_count"]), ("On-time delivery rate", proc["on_time_rate_pct"]),
            ("Average lead time", proc["avg_lead_time_days"]), ("Pending order value", proc["pending_value"]),
            ("Delayed order value", proc["delayed_value"]), ("Active suppliers", proc["supplier_count"]),
        ]
    else:
        rows = [
            ("Total revenue", sales["revenue"]), ("Gross profit", sales["gross_profit"]),
            ("Net profit", fin["net_profit"]), ("Net profit margin", fin["net_margin_pct"]),
            ("Total orders", sales["orders"]), ("Average order value", sales["aov"]),
            ("Revenue growth vs prior 12m", sales["growth_pct"]), ("Outstanding receivables", fin["outstanding"]),
            ("Overdue receivables", fin["overdue_amount"]), ("Inventory value (cost)", inv["inventory_value"]),
            ("Low / out-of-stock products", f"{inv['low_stock_products']} / {inv['out_of_stock_products']}"),
            ("Total employees", hr["total_employees"]), ("Attendance rate", hr["attendance_rate"]),
            ("Purchase value", proc["total_purchase_value"]), ("Delayed purchase orders", proc["delayed_count"]),
        ]
    return [(label, _fmt_kpi(label, value)) for label, value in rows]


def kpi_table(bi: BusinessIntelligence, department: str = "Executive") -> pd.DataFrame:
    return pd.DataFrame(kpi_rows(bi, department), columns=["Metric", "Value"])


# ---------------------------------------------------------------------------
# Executive summary (deterministic, data-backed)
# ---------------------------------------------------------------------------
def generate_executive_summary(bi: BusinessIntelligence, include_recommendations: bool = True, limit: int = 5) -> str:
    k = bi.all_kpis()
    sales, inv, fin, hr, proc = k["sales"], k["inventory"], k["finance"], k["hr"], k["procurement"]
    period = describe_period(bi.start, bi.end)
    alerts = bi.alerts()
    recommendations = bi.recommendations(limit=limit) if include_recommendations else []

    lines: list[str] = [
        "# Executive Summary",
        "",
        f"**Period:** {period}  ",
        f"**Generated:** {date.today().strftime('%d %B %Y')}  ",
        f"**Organisation:** {settings.company_name}  ",
        "**Data source:** synthetic ERP database (generated for academic demonstration)",
        "",
        "## Performance at a glance",
        "",
        f"Revenue reached **{money(fin['revenue'])}** from **{number(sales['orders'])}** orders "
        f"(average order value {money(sales['aov'])}), producing a gross profit of {money(fin['gross_profit'])} "
        f"({pct(fin['gross_margin_pct'])} gross margin). After {money(fin['opex'])} of operating expenses, "
        f"net profit was **{money(fin['net_profit'])}**, a net margin of **{pct(fin['net_margin_pct'])}**.",
        "",
    ]
    if sales["growth_pct"] is not None:
        direction = "grew" if sales["growth_pct"] >= 0 else "declined"
        lines.append(
            f"Revenue {direction} **{abs(sales['growth_pct']):.1f}%** over the latest 12 months compared with the prior 12 months "
            f"({money(sales['revenue_previous_12m'])} to {money(sales['revenue_latest_12m'])})."
        )
    else:
        lines.append("Revenue growth versus the prior 12 months could not be computed because comparable history is unavailable.")
    lines.extend([
        "",
        "## Business highlights",
        "",
        f"- **Sales:** {sales['best_product'] or 'n/a'} was the top product ({money(sales['best_product_revenue'])}); "
        f"{sales['best_region'] or 'n/a'} was the strongest region ({money(sales['best_region_revenue'])}).",
        f"- **Inventory:** {money(inv['inventory_value'])} of stock at cost across {inv['locations']} warehouses "
        f"({number(inv['total_units'])} units, {inv['total_skus']} SKUs).",
        f"- **Workforce:** {hr['total_employees']} employees, average salary {money(hr['avg_salary'])}, "
        f"attendance rate {pct(hr['attendance_rate'])}.",
        f"- **Procurement:** {money(proc['total_purchase_value'])} of purchases across {proc['po_count']} orders; "
        f"on-time delivery rate {pct(proc['on_time_rate_pct'])}.",
        f"- **Receivables:** {money(fin['outstanding'])} outstanding, of which {money(fin['overdue_amount'])} is overdue "
        f"across {fin['overdue_count']} invoices.",
        "",
        "## Key risks and alerts",
        "",
    ])
    if alerts:
        for alert in alerts[:5]:
            lines.append(f"- **[{alert['severity']}] {alert['title']} ({alert['module']}):** {alert['message']}")
    else:
        lines.append("- No critical alerts were triggered by the current data.")
    lines.extend(["", "## Recommended actions", ""])
    if recommendations:
        for index, rec in enumerate(recommendations, start=1):
            lines.append(
                f"{index}. **[{rec['severity']}] {rec['title']}** ({rec['module']}) - {rec['action']}  \n"
                f"   *Issue:* {rec['issue']} *Supporting data:* {rec['evidence']}"
            )
    else:
        lines.append("- No recommendations were generated for the current data.")
    lines.extend([
        "",
        "## Methodology and data note",
        "",
        "All figures are computed from ERP database records using validated Python/pandas and SQL queries. "
        "Recommendations are rule-based suggestions derived from current metrics, not forecasts. "
        "The dataset is synthetic and deterministic, generated for academic evaluation; it does not represent any real company.",
        "",
    ])
    return "\n".join(lines)


def department_overview(bi: BusinessIntelligence, department: str) -> str:
    k = bi.all_kpis()
    sales, inv, fin, hr, proc = k["sales"], k["inventory"], k["finance"], k["hr"], k["procurement"]
    if department == "Sales":
        growth = (
            f"Revenue {'grew' if sales['growth_pct'] >= 0 else 'declined'} {abs(sales['growth_pct']):.1f}% versus the prior 12 months."
            if sales["growth_pct"] is not None else "No comparable prior-year revenue is available."
        )
        return (
            f"Revenue totalled {money(sales['revenue'])} from {number(sales['orders'])} orders, with an average order value of "
            f"{money(sales['aov'])} and a gross margin of {pct(sales['gross_margin_pct'])}. {growth} "
            f"The top product was {sales['best_product'] or 'n/a'} and the strongest region was {sales['best_region'] or 'n/a'}."
        )
    if department == "Inventory":
        return (
            f"Inventory on hand is {number(inv['total_units'])} units across {inv['total_skus']} SKUs and {inv['locations']} warehouses, "
            f"valued at {money(inv['inventory_value'])} at cost ({money(inv['retail_value'])} at retail). "
            f"There are {inv['low_stock_products']} low-stock and {inv['out_of_stock_products']} out-of-stock products."
        )
    if department == "Finance":
        return (
            f"Revenue of {money(fin['revenue'])} and cost of goods sold of {money(fin['cogs'])} produced a gross profit of "
            f"{money(fin['gross_profit'])} ({pct(fin['gross_margin_pct'])}). Operating expenses of {money(fin['opex'])} left a net profit of "
            f"{money(fin['net_profit'])} ({pct(fin['net_margin_pct'])} net margin). Outstanding receivables total {money(fin['outstanding'])}, "
            f"including {money(fin['overdue_amount'])} overdue."
        )
    if department == "Human Resources":
        return (
            f"The company employs {hr['total_employees']} people across {hr['departments']} departments, with an average salary of "
            f"{money(hr['avg_salary'])} and a monthly payroll of {money(hr['monthly_payroll'])}. The attendance rate is "
            f"{pct(hr['attendance_rate'])}, and {hr['open_positions']} positions are currently open."
        )
    if department == "Procurement":
        return (
            f"Purchase value totalled {money(proc['total_purchase_value'])} across {proc['po_count']} purchase orders. "
            f"{proc['pending_count']} orders are pending and {proc['delayed_count']} are delayed. The on-time delivery rate is "
            f"{pct(proc['on_time_rate_pct'])} with an average lead time of {proc['avg_lead_time_days'] if proc['avg_lead_time_days'] is not None else 'n/a'} days."
        )
    return ""


# ---------------------------------------------------------------------------
# Department data tables
# ---------------------------------------------------------------------------
def department_tables(bi: BusinessIntelligence, department: str) -> dict[str, pd.DataFrame]:
    """Return the named DataFrames included in a department report (also used for CSV export)."""
    tables: dict[str, pd.DataFrame] = {}
    if department in ("Executive", "Sales"):
        monthly = bi.monthly_finance(months=12) if department == "Executive" else bi.monthly_sales(months=12)
        tables["Monthly performance"] = monthly
        tables["Revenue by region"] = an.sales_by_region(bi.sales)
        tables["Top products"] = an.sales_by_product(bi.sales, top=10)
    if department == "Sales":
        tables["Top customers"] = an.top_customers(bi.sales, top=10)
        tables["Sales transactions (latest)"] = an.sales_transactions(bi.sales).head(50)
    if department in ("Executive", "Inventory"):
        tables["Inventory by warehouse"] = an.inventory_by_warehouse(bi.inventory)
    if department == "Inventory":
        tables["Inventory by category"] = an.inventory_by_category(bi.inventory)
        tables["Low-stock and out-of-stock items"] = an.stock_alerts(bi.inventory)
        tables["Stock movements (latest)"] = bi.movements.head(50)
    if department in ("Executive", "Finance"):
        tables["Monthly profit and loss"] = bi.monthly_finance(months=12)
    if department == "Finance":
        tables["Operating expenses by category"] = an.expense_breakdown(bi.expenses)
        tables["Receivables aging"] = an.aging_summary(bi.invoices)
        tables["Outstanding invoices"] = an.receivables_table(bi.invoices, top=25)
    if department in ("Executive", "Human Resources"):
        tables["Employees by department"] = an.employees_by_department(bi.employees, bi.attendance)
    if department == "Human Resources":
        tables["Attendance by department"] = an.attendance_summary(bi.attendance)["by_department"]
        tables["Recruitment by department"] = an.recruitment_summary(bi.recruitment)["by_department"]
        employee_columns = ["employee_code", "full_name", "department_name", "position", "hire_date", "salary", "status"]
        tables["Employee directory"] = bi.employees[employee_columns].sort_values("full_name") if not bi.employees.empty else pd.DataFrame(columns=employee_columns)
    if department in ("Executive", "Procurement"):
        tables["Supplier performance"] = bi.supplier_performance().head(10)
    if department == "Procurement":
        tables["Monthly procurement"] = bi.monthly_procurement()
        tables["Delayed purchase orders"] = an.delayed_purchase_orders(bi.purchase_orders_all, as_of=bi.as_of)
        prepared = an.prepare_purchase_orders(bi.purchase_orders_all, as_of=bi.as_of)
        pending_cols = ["po_number", "supplier_name", "order_date", "expected_delivery_date", "status", "total_amount", "delay_days"]
        tables["Pending purchase orders"] = prepared[prepared["is_pending"] == True].sort_values("expected_delivery_date")[pending_cols] if not prepared.empty else pd.DataFrame(columns=pending_cols)  # noqa: E712
        tables["Purchase orders (latest)"] = bi.purchase_orders.head(50)
    if department == "Executive":
        tables["Business alerts"] = pd.DataFrame([
            {"severity": a["severity"], "module": a["module"], "title": a["title"], "message": a["message"]}
            for a in bi.alerts()
        ]) if bi.alerts() else pd.DataFrame(columns=["severity", "module", "title", "message"])
    return tables


# ---------------------------------------------------------------------------
# PDF helpers
# ---------------------------------------------------------------------------
def _styles():
    styles = getSampleStyleSheet()
    return {
        "body": ParagraphStyle("Body", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=DARK, spaceAfter=5),
        "small": ParagraphStyle("Small", parent=styles["BodyText"], fontName="Helvetica", fontSize=8, leading=11, textColor=SLATE),
        "h1": ParagraphStyle("H1", parent=styles["Heading1"], fontName="Helvetica-Bold", fontSize=14, leading=18, textColor=DARK, spaceBefore=10, spaceAfter=6),
        "h2": ParagraphStyle("H2", parent=styles["Heading2"], fontName="Helvetica-Bold", fontSize=11.5, leading=15, textColor=INDIGO, spaceBefore=8, spaceAfter=5),
        "title": ParagraphStyle("TitleWhite", parent=styles["Title"], fontName="Helvetica-Bold", fontSize=21, leading=25, textColor=colors.white, alignment=0, spaceAfter=2),
        "subtitle": ParagraphStyle("SubWhite", parent=styles["BodyText"], fontName="Helvetica", fontSize=10, leading=14, textColor=colors.HexColor("#E0E7FF")),
        "cell": ParagraphStyle("Cell", parent=styles["BodyText"], fontName="Helvetica", fontSize=7.2, leading=9.2, textColor=DARK),
        "cell_header": ParagraphStyle("CellHeader", parent=styles["BodyText"], fontName="Helvetica-Bold", fontSize=7.2, leading=9.2, textColor=colors.white),
        "bullet": ParagraphStyle("Bullet", parent=styles["BodyText"], fontName="Helvetica", fontSize=9.5, leading=13.5, textColor=DARK, leftIndent=10, bulletIndent=0, spaceAfter=3),
    }


def _plain_markdown(markdown: str) -> list[str]:
    """Convert the simple markdown used by the summary into plain lines for the PDF."""
    lines: list[str] = []
    for raw in markdown.splitlines():
        line = raw.strip()
        if not line or line == "---":
            continue
        line = line.replace("**", "").replace("*", "")
        line = line.replace("  ", " ").strip()
        if line.startswith("## "):
            lines.append("##" + line[3:])
        elif line.startswith("# "):
            lines.append("##" + line[2:])
        elif line.startswith("- "):
            lines.append("- " + line[2:])
        else:
            lines.append(line)
    return lines


def _markdown_to_flowables(markdown: str, styles: dict[str, ParagraphStyle]) -> list[Any]:
    flowables: list[Any] = []
    for line in _plain_markdown(markdown):
        if line.startswith("##"):
            flowables.append(Paragraph(escape(line[2:].strip()), styles["h2"]))
        elif line.startswith("- "):
            flowables.append(Paragraph(escape(line[2:].strip()), styles["bullet"], bulletText="\u2022"))
        else:
            flowables.append(Paragraph(escape(line), styles["body"]))
    return flowables


def _scaled_image(path: str, max_width: float, max_height: float | None = None) -> Image | None:
    """Load a PNG fully into memory so the PDF can be built after temp files are removed."""
    try:
        raw = Path(path).read_bytes()
        width_px, height_px = ImageReader(io.BytesIO(raw)).getSize()
    except Exception:
        return None
    if not width_px or not height_px:
        return None
    ratio = height_px / float(width_px)
    width = max_width
    height = width * ratio
    if max_height and height > max_height:
        height = max_height
        width = height / ratio
    return Image(io.BytesIO(raw), width=width, height=height)


def _format_cell(column: str, value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)) or value is pd.NA:
        return "-"
    if isinstance(value, pd.Timestamp):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, (int,)) and not isinstance(value, bool):
        return f"{value:,}"
    if isinstance(value, float):
        lc = column.lower()
        if "pct" in lc or lc.endswith("rate") or "margin" in lc or "share" in lc:
            return f"{value:,.1f}%"
        if any(token in lc for token in ("revenue", "profit", "value", "amount", "cost", "spend", "salary", "payroll", "balance", "opex", "cogs", "aov", "price")):
            return f"{value:,.0f}"
        if any(token in lc for token in ("score", "rating", "ratio", "turnover", "cover", "pct", "rate")):
            return f"{value:,.2f}"
        return f"{value:,.0f}" if float(value).is_integer() else f"{value:,.1f}"
    text = str(value)
    return text if len(text) <= 90 else text[:87] + "..."


def _dataframe_flowable(df: pd.DataFrame, styles: dict[str, ParagraphStyle], max_rows: int = 12, max_cols: int = 9, total_width: float = 17.8 * cm) -> Table | None:
    if df is None or df.empty:
        return None
    work = df.head(max_rows).copy()
    if len(work.columns) > max_cols:
        work = work.iloc[:, :max_cols]
    headers = [str(column).replace("_", " ").title() for column in work.columns]
    data: list[list[Any]] = [[Paragraph(escape(header), styles["cell_header"]) for header in headers]]
    for row in work.itertuples(index=False):
        data.append([
            Paragraph(escape(_format_cell(str(column), value)), styles["cell"])
            for column, value in zip(work.columns, row)
        ])

    # Column widths proportional to the longest displayed content (bounded)
    weights = []
    for index, column in enumerate(work.columns):
        lengths = [len(headers[index])] + [len(str(_format_cell(str(column), value))) for value in work[column].tolist()]
        weights.append(max(5, min(34, max(lengths))))
    total_weight = sum(weights)
    col_widths = [max(1.25 * cm, total_width * weight / total_weight) for weight in weights]
    scale = total_width / sum(col_widths)
    col_widths = [width * scale for width in col_widths]

    table = Table(data, colWidths=col_widths, repeatRows=1, hAlign="LEFT")
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), INDIGO),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]
    for row_index in range(1, len(data)):
        if row_index % 2 == 0:
            style.append(("BACKGROUND", (0, row_index), (-1, row_index), LIGHT))
    table.setStyle(TableStyle(style))
    return table


def _severity_color(severity: str):
    return {"Critical": RED, "High": RED, "Medium": AMBER, "Low": GREEN}.get(severity, SLATE)


def build_pdf_report(
    bi: BusinessIntelligence,
    department: str = "Executive",
    title: str | None = None,
    include_recommendations: bool = True,
    include_charts: bool = True,
) -> bytes:
    """Build a polished PDF report for the selected department and period."""
    if department not in DEPARTMENTS:
        department = "Executive"
    styles = _styles()
    buffer = io.BytesIO()
    period = describe_period(bi.start, bi.end)
    report_title = title or f"{department} Business Report"
    doc = SimpleDocTemplate(
        buffer, pagesize=A4,
        leftMargin=1.6 * cm, rightMargin=1.6 * cm, topMargin=1.5 * cm, bottomMargin=1.7 * cm,
        title=report_title, author="NexusERP Intelligence",
        subject=f"{settings.app_name} - {department} report",
    )
    content_width = A4[0] - 3.2 * cm
    story: list[Any] = []

    # ------------------------------------------------------------- title block
    title_table = Table(
        [[
            Paragraph(escape(report_title), styles["title"]),
            Paragraph(
                f"{escape(settings.app_name)}<br/>{escape(period)}<br/>Generated {date.today().strftime('%d %B %Y')}",
                styles["subtitle"],
            ),
        ]],
        colWidths=[content_width * 0.62, content_width * 0.38],
    )
    title_table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), INDIGO),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LEFTPADDING", (0, 0), (-1, -1), 14),
        ("RIGHTPADDING", (0, 0), (-1, -1), 14),
        ("TOPPADDING", (0, 0), (-1, -1), 14),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 14),
    ]))
    story.append(title_table)
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        f"<b>Department:</b> {escape(department)} &nbsp;|&nbsp; <b>Period:</b> {escape(period)} &nbsp;|&nbsp; "
        f"<b>Data source:</b> synthetic ERP database &nbsp;|&nbsp; <b>Currency:</b> USD",
        styles["small"],
    ))
    story.append(Spacer(1, 8))

    # --------------------------------------------------------- executive summary
    if department == "Executive":
        story.append(Paragraph("Executive Summary", styles["h1"]))
        story.extend(_markdown_to_flowables(generate_executive_summary(bi, include_recommendations=False), styles))
    else:
        story.append(Paragraph(f"{department} Overview", styles["h1"]))
        story.append(Paragraph(escape(department_overview(bi, department)), styles["body"]))

    # -------------------------------------------------------------- KPI table
    story.append(Paragraph("Key Performance Indicators", styles["h2"]))
    kpis = kpi_rows(bi, department)
    half = (len(kpis) + 1) // 2
    left, right = kpis[:half], kpis[half:]
    while len(right) < len(left):
        right.append(("", ""))
    kpi_data = [
        [Paragraph("Metric", styles["cell_header"]), Paragraph("Value", styles["cell_header"]),
         Paragraph("Metric", styles["cell_header"]), Paragraph("Value", styles["cell_header"])]
    ]
    for (label_a, value_a), (label_b, value_b) in zip(left, right):
        kpi_data.append([
            Paragraph(escape(label_a), styles["cell"]), Paragraph(f"<b>{escape(value_a)}</b>", styles["cell"]),
            Paragraph(escape(label_b), styles["cell"]), Paragraph(f"<b>{escape(value_b)}</b>", styles["cell"]),
        ])
    kpi_table_flow = Table(kpi_data, colWidths=[content_width * 0.30, content_width * 0.20, content_width * 0.30, content_width * 0.20], repeatRows=1)
    kpi_style = [
        ("BACKGROUND", (0, 0), (-1, 0), DARK),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("GRID", (0, 0), (-1, -1), 0.4, BORDER),
        ("LEFTPADDING", (0, 0), (-1, -1), 5), ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]
    for row_index in range(1, len(kpi_data)):
        if row_index % 2 == 0:
            kpi_style.append(("BACKGROUND", (0, row_index), (-1, row_index), LIGHT))
    kpi_table_flow.setStyle(TableStyle(kpi_style))
    story.append(kpi_table_flow)
    story.append(Spacer(1, 6))

    # ------------------------------------------------------------------ charts
    if include_charts:
        chart_selection = {
            "Executive": ["sales_trend", "finance_trend", "expenses", "inventory", "hr", "procurement"],
            "Sales": ["sales_trend", "finance_trend"],
            "Inventory": ["inventory"],
            "Finance": ["finance_trend", "expenses", "correlation"],
            "Human Resources": ["hr"],
            "Procurement": ["procurement"],
        }.get(department, [])
        with tempfile.TemporaryDirectory() as tmpdir:
            from src.eda import save_static_charts

            chart_paths = save_static_charts(bi, tmpdir)
            story.append(PageBreak())
            story.append(Paragraph("Visual Analysis", styles["h1"]))
            for name in chart_selection:
                path = chart_paths.get(name)
                image = _scaled_image(path, content_width, max_height=11.5 * cm) if path else None
                if image is not None:
                    story.append(image)
                    story.append(Spacer(1, 6))

    # ------------------------------------------------------------------ tables
    tables = department_tables(bi, department)
    table_names = list(tables.keys())
    if department == "Executive":
        table_names = ["Monthly profit and loss", "Top products", "Revenue by region", "Supplier performance"]
    story.append(PageBreak())
    story.append(Paragraph("Detailed Data Tables", styles["h1"]))
    for name in table_names:
        frame = tables.get(name)
        if frame is None or frame.empty:
            continue
        flow = _dataframe_flowable(frame, styles, max_rows=12, max_cols=9, total_width=content_width)
        if flow is None:
            continue
        story.append(Paragraph(escape(name), styles["h2"]))
        story.append(flow)
        if len(frame) > 12:
            story.append(Paragraph(f"Showing the first 12 of {len(frame):,} rows. Export the CSV from the Reports page for the complete table.", styles["small"]))
        story.append(Spacer(1, 4))

    # --------------------------------------------------------- recommendations
    if include_recommendations:
        module = DEPARTMENT_MODULES.get(department)
        recommendations = bi.recommendations(limit=20)
        if module:
            recommendations = [item for item in recommendations if item["module"] == module]
        recommendations = recommendations[:5]
        if recommendations:
            story.append(Paragraph("Recommended Actions", styles["h1"]))
            story.append(Paragraph(
                "The following suggestions are generated by rule-based analysis of current ERP metrics. "
                "They are recommendations, not forecasts, and should be validated by the responsible manager.",
                styles["small"],
            ))
            story.append(Spacer(1, 4))
            for index, rec in enumerate(recommendations, start=1):
                header_color = _severity_color(rec["severity"]).hexval().replace("0x", "#")
                story.append(Paragraph(
                    f'<font color="{header_color}"><b>{index}. [{escape(rec["severity"])}] {escape(rec["title"])}</b></font> '
                    f'<font color="#64748B">({escape(rec["module"])})</font>',
                    styles["body"],
                ))
                for label, key in (("Issue", "issue"), ("Supporting data", "evidence"), ("Business impact", "impact"), ("Suggested action", "action")):
                    story.append(Paragraph(f"<b>{label}:</b> {escape(str(rec[key]))}", styles["bullet"], bulletText="\u2022"))
                story.append(Spacer(1, 3))

    # ------------------------------------------------------------- methodology
    story.append(Spacer(1, 8))
    story.append(Paragraph("Methodology and Disclaimer", styles["h2"]))
    story.append(Paragraph(
        "All figures in this report are calculated directly from ERP database records using validated SQL and Python/pandas analytics. "
        "Revenue excludes cancelled sales orders. Cost of goods sold is the product unit cost multiplied by the quantity sold. "
        "Net profit equals revenue minus cost of goods sold and operating expenses. Outstanding receivables are unpaid invoice balances "
        "as of the report date; overdue amounts are open invoices past their due date. Inventory is a current snapshot and does not follow the selected date range. "
        "The dataset is synthetic and deterministic, generated for academic demonstration, and does not represent any real organisation. "
        "AI recommendations are rule-based and conditional; they must not be treated as guarantees.",
        styles["small"],
    ))

    def _on_page(canvas, document):
        canvas.saveState()
        canvas.setFont("Helvetica", 7.5)
        canvas.setFillColor(SLATE)
        canvas.drawString(1.6 * cm, 1.0 * cm, f"{settings.app_name} - {department} report")
        canvas.drawRightString(A4[0] - 1.6 * cm, 1.0 * cm, f"Page {document.page}")
        canvas.setStrokeColor(BORDER)
        canvas.setLineWidth(0.5)
        canvas.line(1.6 * cm, 1.25 * cm, A4[0] - 1.6 * cm, 1.25 * cm)
        canvas.restoreState()

    doc.build(story, onFirstPage=_on_page, onLaterPages=_on_page)
    return buffer.getvalue()


def save_pdf_report(pdf_bytes: bytes, filename: str | None = None) -> Path:
    """Persist a generated PDF under ``data/reports`` and return its path."""
    settings.ensure_dirs()
    name = filename or f"erp_report_{date.today().isoformat()}.pdf"
    path = settings.reports_dir / name
    path.write_bytes(pdf_bytes)
    return path
