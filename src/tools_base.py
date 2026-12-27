"""Shared infrastructure for the analytics toolkit (registry, execution, metadata)."""
from __future__ import annotations

import inspect
import logging
from datetime import date
from typing import Any, Callable

import pandas as pd
from sqlalchemy.engine import Engine

from database import queries
from database.connection import get_engine
from src.business_intelligence import BusinessIntelligence
from src.formatting import describe_period, money
from src.prompt_engineering import SUGGESTED_QUESTIONS, all_suggested_questions, help_answer
from src.query_engine import TOOL_DEFINITIONS, ToolResult

logger = logging.getLogger(__name__)


def _period(start: date | None, end: date | None) -> str:
    return describe_period(start, end)


def _filter_text(**filters: Any) -> str:
    parts = []
    for key, value in filters.items():
        if value:
            label = {
                "region": "region", "category": "category", "product": "product",
                "department": "department", "supplier": "supplier",
            }.get(key, key)
            parts.append(f"{label}: {value}")
    return (" (" + "; ".join(parts) + ")") if parts else ""


def _apply_sales_filters(
    df: pd.DataFrame,
    region: str | None = None,
    category: str | None = None,
    product: str | None = None,
) -> pd.DataFrame:
    out = df
    if out is None or out.empty:
        return out
    if region:
        out = out[out["region"].astype(str).str.lower() == str(region).lower()]
    if category:
        out = out[out["category"].astype(str).str.lower() == str(category).lower()]
    if product:
        mask = out["product_name"].astype(str).str.lower() == str(product).lower()
        if not mask.any():
            mask = out["product_name"].astype(str).str.lower().str.contains(str(product).lower(), regex=False)
        out = out[mask]
    return out


def _filter_inventory(df: pd.DataFrame, category: str | None = None) -> pd.DataFrame:
    if df is None or df.empty or not category:
        return df
    return df[df["category"].astype(str).str.lower() == str(category).lower()]


def _growth_sentence(growth: float | None, latest: float, previous: float) -> str:
    if growth is None:
        return "Revenue growth could not be computed because the prior 12-month period has no comparable sales."
    direction = "increased" if growth >= 0 else "decreased"
    return f"Revenue {direction} **{abs(growth):.1f}%** versus the prior 12 months ({money(previous)} to {money(latest)})."


class AnalyticsToolkitBase:
    """Registry and execution layer for validated read-only analytics tools."""

    def __init__(self, engine: Engine | None = None) -> None:
        self.engine = engine or get_engine()
        self.tool_map: dict[str, Callable[..., ToolResult]] = {
            name: getattr(self, name) for name in TOOL_DEFINITIONS
        }
        self._name_cache: dict[str, list[str]] = {}
        self._anchor_cache: date | None = None

    # ------------------------------------------------------------- metadata
    def product_names(self) -> list[str]:
        if "products" not in self._name_cache:
            try:
                self._name_cache["products"] = queries.get_products(self.engine)["name"].astype(str).tolist()
            except Exception:
                self._name_cache["products"] = []
        return self._name_cache["products"]

    def supplier_names(self) -> list[str]:
        if "suppliers" not in self._name_cache:
            try:
                self._name_cache["suppliers"] = queries.get_suppliers(self.engine)["name"].astype(str).tolist()
            except Exception:
                self._name_cache["suppliers"] = []
        return self._name_cache["suppliers"]

    def department_names(self) -> list[str]:
        if "departments" not in self._name_cache:
            try:
                self._name_cache["departments"] = queries.get_departments(self.engine)["name"].astype(str).tolist()
            except Exception:
                self._name_cache["departments"] = []
        return self._name_cache["departments"]

    def anchor_date(self) -> date:
        """Latest sales date in the database (used to anchor relative periods)."""
        if self._anchor_cache is None:
            try:
                _, max_date = queries.get_data_bounds(self.engine)
                self._anchor_cache = max_date or date.today()
            except Exception:
                self._anchor_cache = date.today()
        return self._anchor_cache

    def openai_tools(self) -> list[dict[str, Any]]:
        tools = []
        for name, spec in TOOL_DEFINITIONS.items():
            tools.append({
                "type": "function",
                "function": {
                    "name": name,
                    "description": spec["description"],
                    "parameters": {
                        "type": "object",
                        "properties": spec.get("properties", {}),
                        "required": [],
                        "additionalProperties": False,
                    },
                },
            })
        return tools

    def run(self, tool_name: str, params: dict[str, Any] | None = None) -> ToolResult:
        if tool_name not in self.tool_map:
            return ToolResult(
                tool=tool_name, title="Unknown tool",
                narrative="I do not have an analytics tool called that. Ask me about sales, inventory, finance, HR or procurement instead.",
                summary={"error": "unknown_tool"}, sources=[],
            )
        method = self.tool_map[tool_name]
        signature = inspect.signature(method)
        clean: dict[str, Any] = {}
        for key, value in (params or {}).items():
            if key in signature.parameters and value is not None and value != "":
                clean[key] = value
        try:
            return method(**clean)
        except Exception as exc:  # pragma: no cover - defensive
            logger.exception("Analytics tool %s failed", tool_name)
            return ToolResult(
                tool=tool_name, title="Analysis error",
                narrative=(
                    "I could not complete that analysis because of an internal error "
                    f"({type(exc).__name__}). Please try rephrasing the question or check the data filters."
                ),
                summary={"error": str(exc)}, sources=[], follow_ups=[],
            )

    def _bi(self, start: date | None = None, end: date | None = None) -> BusinessIntelligence:
        return BusinessIntelligence(self.engine, start=start, end=end)

    # ---------------------------------------------------------------- help
    def help(self, greeting: bool = False) -> ToolResult:
        narrative = help_answer()
        if greeting:
            narrative = "Hello! " + narrative
        table = pd.DataFrame([
            {"area": area, "example_question": question}
            for area, questions in SUGGESTED_QUESTIONS.items()
            for question in questions[:2]
        ])
        return ToolResult(
            tool="help", title="Assistant capabilities", narrative=narrative,
            summary={"tools": sorted(self.tool_map)},
            table=table, table_title="Example questions", sources=[],
            follow_ups=all_suggested_questions()[:4],
        )
