"""Combined analytics toolkit used by the assistant, tools and tests."""
from __future__ import annotations

from src.tools_base import AnalyticsToolkitBase
from src.tools_finance_hr import FinanceHRTools
from src.tools_procurement import ProcurementTools
from src.tools_sales_inventory import SalesInventoryTools


class AnalyticsToolkit(SalesInventoryTools, FinanceHRTools, ProcurementTools, AnalyticsToolkitBase):
    """Registry of validated, read-only analytical tools across the five ERP modules."""

    pass
