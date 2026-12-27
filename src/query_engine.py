"""Natural-language understanding: date parsing, entity extraction and intent detection.

Maps questions to a predefined, validated analytics tool. The LLM never writes
or executes SQL; it can only select from these tools (see ``src/tools.py``).
"""
from __future__ import annotations

import calendar
import json
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, TYPE_CHECKING

import numpy as np
import pandas as pd

if TYPE_CHECKING:  # pragma: no cover
    from src.tools import AnalyticsToolkit


# ---------------------------------------------------------------------------
# Serialisation helpers
# ---------------------------------------------------------------------------
def _native(value: Any) -> Any:
    if value is None:
        return None
    if isinstance(value, dict):
        return {str(k): _native(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_native(v) for v in value]
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.strftime("%Y-%m-%d")
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.floating,)):
        number_value = float(value)
        return None if np.isnan(number_value) or np.isinf(number_value) else number_value
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, float):
        if np.isnan(value) or np.isinf(value):
            return None
        return value
    if value is pd.NA or value is pd.NaT:
        return None
    return value


def _records(df: pd.DataFrame | None, limit: int = 15) -> list[dict[str, Any]]:
    if df is None or df.empty:
        return []
    work = df.head(limit).copy()
    for column in work.columns:
        if pd.api.types.is_datetime64_any_dtype(work[column]):
            work[column] = work[column].dt.strftime("%Y-%m-%d")
    try:
        return json.loads(work.to_json(orient="records", date_format="iso"))
    except Exception:  # pragma: no cover
        return [_native(row) for row in work.to_dict(orient="records")]


def _line_chart(x: list[Any], y: list[Any], name: str, x_label: str = "", y_label: str = "") -> dict[str, Any]:
    return {
        "type": "line", "x": [str(v) for v in x], "y": [float(v) for v in y],
        "name": name, "x_label": x_label, "y_label": y_label,
    }


def _bar_chart(x: list[Any], y: list[Any], name: str, orientation: str = "v", x_label: str = "", y_label: str = "") -> dict[str, Any]:
    return {
        "type": "bar", "x": _native(list(x)), "y": _native(list(y)), "name": name,
        "orientation": orientation, "x_label": x_label, "y_label": y_label,
    }


def _pie_chart(labels: list[Any], values: list[Any], name: str) -> dict[str, Any]:
    return {"type": "pie", "labels": [str(v) for v in labels], "values": [float(v) for v in values], "name": name}


def _parse_date(value: Any) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, datetime):
        return value.date()
    if isinstance(value, date):
        return value
    try:
        return pd.Timestamp(str(value)).date()
    except Exception:
        return None


def _clamp_int(value: Any, low: int, high: int, default: int) -> int:
    try:
        parsed = int(float(value))
    except (TypeError, ValueError):
        return default
    return max(low, min(high, parsed))


# ---------------------------------------------------------------------------
# Date range parsing
# ---------------------------------------------------------------------------
NUMBER_WORDS = {
    "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8,
    "nine": 9, "ten": 10, "eleven": 11, "twelve": 12, "eighteen": 18, "twenty-four": 24,
}


def _shift_months(value: date, months: int) -> date:
    total = value.year * 12 + (value.month - 1) + months
    year, month = divmod(total, 12)
    month += 1
    day = min(value.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def _quarter_bounds(year: int, quarter: int) -> tuple[date, date]:
    start_month = (quarter - 1) * 3 + 1
    end_month = start_month + 2
    return date(year, start_month, 1), date(year, end_month, calendar.monthrange(year, end_month)[1])


def parse_date_range(text: str, reference: date | None = None) -> tuple[date | None, date | None]:
    """Extract an explicit or relative date range from a question."""
    anchor = reference or date.today()
    lower = text.lower()

    def _num(token: str) -> int | None:
        token = token.strip().lower()
        if token.isdigit():
            return int(token)
        return NUMBER_WORDS.get(token)

    match = re.search(
        r"\b(?:last|past|previous|trailing)\s+(\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|eighteen|twenty-four)\s+(day|week|month|quarter|year)s?\b",
        lower,
    )
    if match:
        amount = _num(match.group(1)) or 1
        unit = match.group(2)
        if unit == "day":
            return anchor - timedelta(days=amount - 1), anchor
        if unit == "week":
            return anchor - timedelta(days=7 * amount - 1), anchor
        if unit == "month":
            return _shift_months(anchor, -amount) + timedelta(days=1), anchor
        if unit == "quarter":
            return _shift_months(anchor, -3 * amount) + timedelta(days=1), anchor
        if unit == "year":
            return _shift_months(anchor, -12 * amount) + timedelta(days=1), anchor

    if re.search(r"\b(ytd|year[- ]to[- ]date)\b", lower):
        return date(anchor.year, 1, 1), anchor
    if re.search(r"\b(this year|current year)\b", lower):
        return date(anchor.year, 1, 1), anchor
    if re.search(r"\b(last year|previous year)\b", lower):
        return date(anchor.year - 1, 1, 1), date(anchor.year - 1, 12, 31)
    if re.search(r"\b(this quarter|current quarter)\b", lower):
        quarter = (anchor.month - 1) // 3 + 1
        start, _ = _quarter_bounds(anchor.year, quarter)
        return start, anchor
    if re.search(r"\b(last quarter|previous quarter)\b", lower):
        quarter = (anchor.month - 1) // 3 + 1
        if quarter == 1:
            return _quarter_bounds(anchor.year - 1, 4)
        return _quarter_bounds(anchor.year, quarter - 1)
    if re.search(r"\b(this month|current month)\b", lower):
        return date(anchor.year, anchor.month, 1), anchor
    if re.search(r"\b(last month|previous month)\b", lower):
        previous = _shift_months(date(anchor.year, anchor.month, 1), -1)
        return previous, date(previous.year, previous.month, calendar.monthrange(previous.year, previous.month)[1])

    match = re.search(r"\b(?:last|past|previous|trailing)\s+(day|week|month|quarter|year)\b", lower)
    if match:
        return parse_date_range(f"last 1 {match.group(1)}", anchor)

    match = re.search(r"\bq([1-4])\s*(?:of\s*)?(20\d{2})\b", lower)
    if match:
        return _quarter_bounds(int(match.group(2)), int(match.group(1)))
    match = re.search(r"\b(20\d{2})\s*q([1-4])\b", lower)
    if match:
        return _quarter_bounds(int(match.group(1)), int(match.group(2)))

    for ordinal, quarter in (("first|1st", 1), ("second|2nd", 2), ("third|3rd", 3), ("fourth|4th", 4)):
        match = re.search(rf"\b(?:{ordinal})\s+quarter(?:\s+of)?\s*(20\d{{2}})\b", lower)
        if match:
            return _quarter_bounds(int(match.group(1)), quarter)

    match = re.search(r"\bsince\s+(20\d{2})\b", lower)
    if match:
        return date(int(match.group(1)), 1, 1), anchor

    match = re.search(r"\bbetween\s+(20\d{2})\s+and\s+(20\d{2})\b", lower)
    if match:
        year_a, year_b = sorted((int(match.group(1)), int(match.group(2))))
        return date(year_a, 1, 1), date(year_b, 12, 31)

    match = re.search(r"\b(?:in|for|during|of|from)\s+(20\d{2})\b", lower)
    if match:
        year = int(match.group(1))
        if year == anchor.year:
            return date(year, 1, 1), anchor
        return date(year, 1, 1), date(year, 12, 31)

    return None, None


# ---------------------------------------------------------------------------
# Entity extraction
# ---------------------------------------------------------------------------
REGION_PATTERNS = [
    (r"\b(north america|north american|united states|usa|u\.s\.|canada)\b", "North America"),
    (r"\b(europe|european)\b", "Europe"),
    (r"\b(middle east|mena|gulf region)\b", "Middle East"),
    (r"\b(africa|african)\b", "Africa"),
    (r"\b(asia[- ]pacific|asia pacific|apac|asia)\b", "Asia-Pacific"),
]
CATEGORY_PATTERNS = [
    (r"\belectronics\b", "Electronics"),
    (r"\boffice supplies\b|\boffice products\b", "Office Supplies"),
    (r"\bfurniture\b", "Furniture"),
    (r"\bsoftware\b", "Software"),
    (r"\baccessories\b", "Accessories"),
    (r"\bindustrial\b", "Industrial"),
]


def _extract_region(text: str) -> str | None:
    for pattern, name in REGION_PATTERNS:
        if re.search(pattern, text):
            return name
    return None


def _extract_category(text: str) -> str | None:
    for pattern, name in CATEGORY_PATTERNS:
        if re.search(pattern, text):
            return name
    return None


def _extract_limit(text: str, default: int) -> int:
    patterns = [
        r"\btop\s+(\d+)\b", r"\bbest\s+(\d+)\b",
        r"\b(\d+)\s+(?:best|top|largest|biggest|highest)\b",
        r"\blimit\s+(?:to\s+)?(\d+)\b", r"\bshow\s+(?:me\s+)?(\d+)\b",
        r"\b(\d+)\s+(?:products?|customers?|suppliers?|orders?|invoices?|items?|records?)\b",
    ]
    for pattern in patterns:
        match = re.search(pattern, text)
        if match:
            return _clamp_int(match.group(1), 1, 20, default)
    return default


def _extract_department(question: str, toolkit: "AnalyticsToolkit | None") -> str | None:
    if toolkit is None:
        return None
    names = toolkit.department_names()
    if not names:
        return None
    lower = question.lower()
    aliases = {name.lower(): name for name in names}
    if "Human Resources" in names:
        aliases["hr"] = "Human Resources"
    if "Customer Support" in names:
        aliases["support"] = "Customer Support"
        aliases["customer service"] = "Customer Support"
    for alias in sorted(aliases, key=len, reverse=True):
        if alias == "it":
            if re.search(r"\bIT\b", question) or "it department" in lower or "it team" in lower:
                return aliases[alias]
            continue
        if re.search(rf"\b{re.escape(alias)}\b", lower):
            return aliases[alias]
    return None


def _extract_supplier(text: str, toolkit: "AnalyticsToolkit | None") -> str | None:
    if toolkit is None:
        return None
    names = toolkit.supplier_names()
    for name in sorted(names, key=len, reverse=True):
        if name.lower() in text:
            return name
    tokens = [name for name in names if len(name.split()[0]) >= 5 and name.split()[0].lower() in text]
    if len(tokens) == 1:
        return tokens[0]
    return None


def _extract_product(text: str, toolkit: "AnalyticsToolkit | None") -> str | None:
    if toolkit is None:
        return None
    names = toolkit.product_names()
    for name in sorted(names, key=len, reverse=True):
        if name.lower() in text:
            return name
    stopwords = {
        "office", "supplies", "supply", "wireless", "portable", "industrial", "thermal", "safety",
        "digital", "smart", "heavy", "ergonomic", "standing", "conference", "rugged",
    }
    words = set(re.findall(r"[a-z0-9]+", text))
    matches: set[str] = set()
    for name in names:
        tokens = [token for token in re.findall(r"[a-z0-9]+", name.lower()) if len(token) >= 5 and token not in stopwords]
        if any(token in words for token in tokens):
            matches.add(name)
    if len(matches) == 1:
        return next(iter(matches))
    return None


# ---------------------------------------------------------------------------
# Intent rules (ordered: specific -> general)
# ---------------------------------------------------------------------------
INTENT_RULES: list[dict[str, Any]] = [
    {"intent": "greeting", "tool": "help", "confidence": 0.95,
     "patterns": [r"^(hi|hello|hey|good\s+(morning|afternoon|evening)|salam|salut|bonjour)\b"]},
    {"intent": "help", "tool": "help", "confidence": 0.95,
     "patterns": [r"\b(what can you do|how can you help|your capabilities|capabilities|^help$|give me examples|what questions|show me examples|what do you do|how do you work|what can i ask)\b"]},
    {"intent": "recommendations", "tool": "business_recommendations", "confidence": 0.92,
     "patterns": [r"\b(recommend|recommendations?|what should (we|i) do|improve (profit|profitability|margin)|biggest (business )?(problems?|issues?|risks?)|business (problems?|issues?|risks?)|action plan|what needs (attention|fixing)|prioriti[sz]e|opportunit(y|ies)|what can we improve)\b"]},
    {"intent": "business_overview", "tool": "business_overview", "confidence": 0.92,
     "patterns": [r"\b(complete business|business performance|executive summary|overall (business|performance)|company performance|how is the business|business overview|full analysis|complete analysis|health check|summary of the business|overview of the business|business summary|company overview)\b"]},
    {"intent": "delayed_po", "tool": "delayed_purchase_orders", "confidence": 0.9,
     "patterns": [r"\b(delayed|late|overdue)\b.*\b(purchase orders?|pos?|orders?|deliver(y|ies)|suppliers?)\b",
                  r"\b(purchase orders?|pos?|suppliers?)\b.*\b(delayed|late|overdue)\b"]},
    {"intent": "pending_po", "tool": "pending_purchase_orders", "confidence": 0.88,
     "patterns": [r"\b(pending|open|awaiting|not yet (received|delivered))\b.*\b(purchase orders?|pos?|orders?|deliver(y|ies)|suppliers?)\b",
                  r"\b(purchase orders?|pos?)\b.*\b(pending|open|awaiting)\b"]},
    {"intent": "supplier_performance", "tool": "supplier_performance", "confidence": 0.9,
     "patterns": [r"\b(suppliers?|vendors?)\b.*\b(best|worst|performance|ranking|rank(ed|ing)?|reliable|reliability|score|scores|top|compare|comparison|good|poor|strongest|weakest)\b",
                  r"\b(best|worst|top|rank)\b.*\b(suppliers?|vendors?)\b"]},
    {"intent": "procurement", "tool": "procurement_summary", "confidence": 0.82,
     "patterns": [r"\b(purchase|purchases|purchasing|procurement|suppliers?|vendors?)\b"]},
    {"intent": "restock", "tool": "restock_recommendations", "confidence": 0.9,
     "patterns": [r"\b(restock|reorder|replenish|replenishment|need restocking|needs restocking|to restock|order more)\b"]},
    {"intent": "low_stock", "tool": "low_stock_products", "confidence": 0.9,
     "patterns": [r"\b(low stock|low-stock|below reorder|running low|stock alert|understocked|low inventory|minimum stock)\b"]},
    {"intent": "out_of_stock", "tool": "out_of_stock_products", "confidence": 0.9,
     "patterns": [r"\b(out of stock|out-of-stock|stockouts?|zero stock|no stock|sold out|unavailable)\b"]},
    {"intent": "inventory", "tool": "inventory_summary", "confidence": 0.85,
     "patterns": [r"\b(inventory|stock|warehouse|warehouses|stock movements?|availability|sku|skus|inventory value|stock value|valuation)\b"]},
    {"intent": "outstanding", "tool": "outstanding_invoices", "confidence": 0.9,
     "patterns": [r"\b(outstanding|unpaid|receivables?|overdue invoices?|who owes|pending payments|collections?|accounts receivable|money owed|owed)\b"]},
    {"intent": "expenses", "tool": "expense_breakdown", "confidence": 0.88,
     "patterns": [r"\b(expenses?|spending|spend|expense breakdown|biggest costs?|highest costs?|largest costs?|where (is|does) (the )?money go|cost breakdown|operating costs?)\b"]},
    {"intent": "salary", "tool": "salary_analysis", "confidence": 0.9,
     "patterns": [r"\b(salar(y|ies)|payroll|wages?|compensation|average pay|avg pay|average salary|pay scale)\b"]},
    {"intent": "attendance", "tool": "attendance_summary", "confidence": 0.9,
     "patterns": [r"\b(attendance|absent(eeism)?|present(eeism)?|remote work|working hours|hours worked|time and attendance)\b"]},
    {"intent": "recruitment", "tool": "recruitment_summary", "confidence": 0.9,
     "patterns": [r"\b(recruit(ment|ing)?|hiring|hires?|candidates?|vacanc(y|ies)|open (roles|positions)|job openings?|applicants?|time to hire)\b"]},
    {"intent": "hr_department", "tool": "employees_by_department", "confidence": 0.9,
     "patterns": [r"\b(how many employees|employees? (in|by|per|across) (each |the )?departments?|departments? (with|has|have|by) (the )?(most|largest|highest)|headcount|workforce|staff by department|employees by department|department distribution|which department|number of employees|employee count|total employees|staff distribution)\b"]},
    {"intent": "hr", "tool": "hr_summary", "confidence": 0.8,
     "patterns": [r"\b(employees?|staff|human resources|hr|personnel|workforce)\b"]},
    {"intent": "profit", "tool": "finance_summary", "confidence": 0.9,
     "patterns": [r"\b(net profit|profit margin|profitability|profitable|gross profit|gross margin|net margin|bottom line|net income|earnings|margin)\b"]},
    {"intent": "finance", "tool": "finance_summary", "confidence": 0.88,
     "patterns": [r"\b(finance|financial|income|revenue vs\.? expenses|revenue and expenses|cash flow|p&l|profit and loss|financial performance|financial summary)\b"]},
    {"intent": "top_products", "tool": "top_products", "confidence": 0.9,
     "patterns": [r"\b(best[- ]selling|best products?|top products?|top[- ]selling|highest revenue products?|which products?|product generates|most (sold|popular)|top items?|best performers?|best performing products?|products? (with|by) the (highest|most)|most profitable products?|products? (sell|sold) the most|(?:top|best)\s+\d+\s+(?:products?|items?))\b"]},
    {"intent": "top_customers", "tool": "top_customers", "confidence": 0.9,
     "patterns": [r"\b(top customers?|best customers?|biggest customers?|largest customers?|key accounts?|customer ranking|which customers?|customers? (with|by) the (highest|most)|(?:top|best)\s+\d+\s+customers?)\b"]},
    {"intent": "regions", "tool": "sales_by_region", "confidence": 0.88,
     "patterns": [r"\b(regions?|regional|geograph(y|ic)|countries|by region|compare sales|sales comparison|which region|regions? performance|sales by region)\b"]},
    {"intent": "monthly_sales", "tool": "monthly_sales_trend", "confidence": 0.85,
     "patterns": [r"\b(monthly sales|sales growth|growth (trend|rate)?|trend|over time|month by month|monthly trend|month[- ]over[- ]month|yoy|year[- ]over[- ]year|seasonality|monthly revenue|sales by month|revenue by month|growth)\b"]},
    {"intent": "sales", "tool": "sales_summary", "confidence": 0.8,
     "patterns": [r"\b(total sales|sales|revenue|turnover|how much did we sell|average order value|order value|number of orders|total orders|orders|sold|top line|revenue total)\b"]},
]


@dataclass
class IntentMatch:
    intent: str
    tool: str
    params: dict[str, Any] = field(default_factory=dict)
    confidence: float = 0.0
    matched: list[str] = field(default_factory=list)
    normalized_question: str = ""


def _normalize(question: str) -> str:
    text = question.replace("\u2019", "'").replace("\u2018", "'").lower()
    return re.sub(r"\s+", " ", text).strip()


def detect_intent(question: str, toolkit: "AnalyticsToolkit | None" = None) -> IntentMatch:
    """Map a natural-language question to a validated analytics tool and parameters."""
    text = _normalize(question)
    reference = toolkit.anchor_date() if toolkit else date.today()
    start, end = parse_date_range(text, reference)

    selected: dict[str, Any] | None = None
    matched_text = ""
    for rule in INTENT_RULES:
        for pattern in rule["patterns"]:
            match = re.search(pattern, text, flags=re.I)
            if match:
                selected = rule
                matched_text = match.group(0)
                break
        if selected:
            break
    if not selected:
        return IntentMatch("fallback", "help", {}, 0.0, [], text)

    tool = selected["tool"]
    params: dict[str, Any] = {}
    if start:
        params["start_date"] = start.isoformat()
    if end:
        params["end_date"] = end.isoformat()

    region = _extract_region(text)
    category = _extract_category(text)
    product = _extract_product(text, toolkit)

    if tool in ("sales_summary", "top_products", "monthly_sales_trend", "top_customers"):
        if region:
            params["region"] = region
        if category:
            params["category"] = category
        if product:
            params["product"] = product
    if tool == "top_products":
        params["limit"] = _extract_limit(text, 5)
        params["metric"] = "units" if re.search(r"\b(units?|quantity|quantities|volume|most sold)\b", text) else "revenue"
    if tool == "top_customers":
        params["limit"] = _extract_limit(text, 5)
    if tool in ("inventory_summary", "low_stock_products", "out_of_stock_products", "restock_recommendations") and category:
        params["category"] = category
    if tool in ("hr_summary", "employees_by_department", "salary_analysis", "attendance_summary", "recruitment_summary"):
        department = _extract_department(question, toolkit)
        if department:
            params["department"] = department
    if tool == "expense_breakdown" and ("department" in text or "team" in text):
        department = _extract_department(question, toolkit)
        if department:
            params["department"] = department
    if tool in ("procurement_summary", "supplier_performance", "delayed_purchase_orders", "pending_purchase_orders"):
        supplier = _extract_supplier(text, toolkit)
        if supplier:
            params["supplier"] = supplier
    if tool == "supplier_performance":
        params["limit"] = _extract_limit(text, 8)
    if tool in ("low_stock_products", "out_of_stock_products", "restock_recommendations",
                "delayed_purchase_orders", "pending_purchase_orders", "outstanding_invoices"):
        params["limit"] = _extract_limit(text, 10)
    if tool == "business_recommendations":
        params["limit"] = _extract_limit(text, 5)
        for module, pattern in (
            ("Sales", r"\bsales\b"), ("Inventory", r"\b(inventory|stock)\b"),
            ("Finance", r"\b(finance|financial|expenses?|profit)\b"),
            ("HR", r"\b(hr|human resources|employees?|workforce)\b"),
            ("Procurement", r"\b(procurement|purchas(e|ing)|suppliers?)\b"),
        ):
            if re.search(pattern, text):
                params["module"] = module
                break
    if tool == "help" and selected["intent"] == "greeting":
        params["greeting"] = True

    confidence = float(selected.get("confidence", 0.85))
    return IntentMatch(selected["intent"], tool, params, confidence, [matched_text], text)


# ---------------------------------------------------------------------------
# Tool result container
# ---------------------------------------------------------------------------
@dataclass
class ToolResult:
    tool: str
    title: str
    narrative: str
    summary: dict[str, Any] = field(default_factory=dict)
    table: pd.DataFrame | None = None
    table_title: str | None = None
    chart: dict[str, Any] | None = None
    sources: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    follow_ups: list[str] = field(default_factory=list)

    def to_llm_payload(self) -> dict[str, Any]:
        return {
            "tool": self.tool,
            "title": self.title,
            "summary": _native(self.summary),
            "table_title": self.table_title,
            "table": _records(self.table, 12),
            "sources": self.sources,
            "notes": self.notes,
        }


# ---------------------------------------------------------------------------
# OpenAI function-calling schemas
# ---------------------------------------------------------------------------
DATE_PROPS = {
    "start_date": {"type": "string", "description": "Inclusive start date in YYYY-MM-DD format (optional)."},
    "end_date": {"type": "string", "description": "Inclusive end date in YYYY-MM-DD format (optional)."},
}
LIMIT_PROP = {"type": "integer", "description": "Maximum number of rows to return (1-20).", "minimum": 1, "maximum": 20}
REGION_PROP = {"type": "string", "description": "Optional region filter: North America, Europe, Middle East, Africa or Asia-Pacific."}
CATEGORY_PROP = {"type": "string", "description": "Optional product category filter: Electronics, Office Supplies, Furniture, Software, Accessories or Industrial."}
DEPARTMENT_PROP = {"type": "string", "description": "Optional department name filter."}
SUPPLIER_PROP = {"type": "string", "description": "Optional supplier name filter."}

TOOL_DEFINITIONS: dict[str, dict[str, Any]] = {
    "sales_summary": {
        "description": "Sales KPIs: total revenue, order count, units, average order value, gross profit, 12-month revenue growth and top product/region. Optional date, region, category and product filters.",
        "properties": {**DATE_PROPS, "region": REGION_PROP, "category": CATEGORY_PROP, "product": {"type": "string", "description": "Optional product name filter."}},
    },
    "top_products": {
        "description": "Top products ranked by revenue or units, with revenue share and gross margin.",
        "properties": {**DATE_PROPS, "region": REGION_PROP, "category": CATEGORY_PROP, "metric": {"type": "string", "enum": ["revenue", "units"], "description": "Ranking metric (default revenue)."}, "limit": LIMIT_PROP},
    },
    "sales_by_region": {
        "description": "Revenue, orders, units, profit and share by sales region.",
        "properties": {**DATE_PROPS, "category": CATEGORY_PROP},
    },
    "monthly_sales_trend": {
        "description": "Monthly revenue, orders, units and gross profit time series with growth summary.",
        "properties": {**DATE_PROPS, "region": REGION_PROP, "category": CATEGORY_PROP, "months": {"type": "integer", "description": "Number of most recent months when no explicit dates are given (default 12).", "minimum": 1, "maximum": 48}},
    },
    "top_customers": {
        "description": "Top customers ranked by revenue with orders, average order value and revenue share.",
        "properties": {**DATE_PROPS, "region": REGION_PROP, "limit": LIMIT_PROP},
    },
    "inventory_summary": {
        "description": "Inventory KPIs: total units, SKU count, inventory value at cost and retail, low-stock and out-of-stock counts, stock turnover, and value by warehouse.",
        "properties": {"category": CATEGORY_PROP},
    },
    "low_stock_products": {
        "description": "Products whose stock is at or below the reorder level, with reorder suggestions.",
        "properties": {"category": CATEGORY_PROP, "limit": LIMIT_PROP},
    },
    "out_of_stock_products": {
        "description": "Products with zero stock on hand, with suggested replenishment quantities.",
        "properties": {"category": CATEGORY_PROP, "limit": LIMIT_PROP},
    },
    "restock_recommendations": {
        "description": "Combined low-stock and out-of-stock replenishment list with suggested order quantities and estimated costs.",
        "properties": {"category": CATEGORY_PROP, "limit": LIMIT_PROP},
    },
    "finance_summary": {
        "description": "Financial KPIs: revenue, cost of goods sold, gross profit, operating expenses, net profit, margins and outstanding receivables. Optional date range.",
        "properties": {**DATE_PROPS},
    },
    "expense_breakdown": {
        "description": "Operating expenses by category with totals and shares. Optional date range and department filter.",
        "properties": {**DATE_PROPS, "department": DEPARTMENT_PROP, "limit": LIMIT_PROP},
    },
    "outstanding_invoices": {
        "description": "Outstanding and overdue customer invoices with balances, aging and days overdue.",
        "properties": {"limit": LIMIT_PROP},
    },
    "hr_summary": {
        "description": "Workforce KPIs: headcount, average salary, payroll, attendance rate, open positions and department distribution.",
        "properties": {"department": DEPARTMENT_PROP},
    },
    "employees_by_department": {
        "description": "Employee headcount, average salary and attendance rate by department.",
        "properties": {"department": DEPARTMENT_PROP},
    },
    "salary_analysis": {
        "description": "Salary statistics overall and by department (average, median, minimum, maximum, total payroll).",
        "properties": {"department": DEPARTMENT_PROP},
    },
    "attendance_summary": {
        "description": "Attendance rate and status breakdown overall and by department.",
        "properties": {"department": DEPARTMENT_PROP},
    },
    "recruitment_summary": {
        "description": "Recruitment pipeline: open/closed roles, candidates, interviews, offers, hires and time to close.",
        "properties": {},
    },
    "procurement_summary": {
        "description": "Procurement KPIs: purchase value, order counts, pending and delayed orders, on-time rate, lead time and top suppliers. Optional date range and supplier filter.",
        "properties": {**DATE_PROPS, "supplier": SUPPLIER_PROP},
    },
    "supplier_performance": {
        "description": "Supplier scorecard: rating, spend, on-time delivery, delays, composite score and grade.",
        "properties": {"supplier": SUPPLIER_PROP, "limit": LIMIT_PROP},
    },
    "delayed_purchase_orders": {
        "description": "Purchase orders that are delayed or were delivered late, with delay days and value.",
        "properties": {"supplier": SUPPLIER_PROP, "limit": LIMIT_PROP},
    },
    "pending_purchase_orders": {
        "description": "Purchase orders that are pending or approved but not yet delivered.",
        "properties": {"supplier": SUPPLIER_PROP, "limit": LIMIT_PROP},
    },
    "business_overview": {
        "description": "Complete cross-module business performance analysis with KPIs, alerts and top recommendations. Optional date range for sales, finance and procurement.",
        "properties": {**DATE_PROPS},
    },
    "business_recommendations": {
        "description": "Rule-based business recommendations derived from ERP metrics, each with issue, supporting data, impact and suggested action.",
        "properties": {"limit": LIMIT_PROP, "module": {"type": "string", "enum": ["Sales", "Inventory", "Finance", "HR", "Procurement"], "description": "Optional module filter."}},
    },
    "help": {
        "description": "Describe the assistant's capabilities and example questions.",
        "properties": {"greeting": {"type": "boolean", "description": "Set true when the user only greeted the assistant."}},
    },
}
