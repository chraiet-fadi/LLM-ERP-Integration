"""AI assistant tests: intent detection, offline Demo mode, verified numbers and LLM function calling."""
from __future__ import annotations

import json
from datetime import date
from types import SimpleNamespace

import pytest

from database.queries import get_table_counts
from src import analytics as an
from src.llm_assistant import ERPAssistant
from src.prompt_engineering import DEMO_NOTICE, FALLBACK_NOTICE
from src.query_engine import TOOL_DEFINITIONS, detect_intent, parse_date_range

# ---------------------------------------------------------------------------
# Intent routing
# ---------------------------------------------------------------------------
ROUTING_CASES = [
    ("What are the total sales?", "sales_summary"),
    ("How much revenue did we make?", "sales_summary"),
    ("Which product generates the highest revenue?", "top_products"),
    ("What are the best selling products?", "top_products"),
    ("Compare sales between regions.", "sales_by_region"),
    ("Show monthly sales growth.", "monthly_sales_trend"),
    ("Who are our top customers?", "top_customers"),
    ("Which products have low stock?", "low_stock_products"),
    ("Which products are out of stock?", "out_of_stock_products"),
    ("What is the total inventory value?", "inventory_summary"),
    ("Which products need restocking?", "restock_recommendations"),
    ("What is the company's net profit?", "finance_summary"),
    ("Calculate the profit margin.", "finance_summary"),
    ("What are the highest expenses?", "expense_breakdown"),
    ("Show outstanding payments.", "outstanding_invoices"),
    ("How many employees work in each department?", "employees_by_department"),
    ("What is the average salary?", "salary_analysis"),
    ("Which department has the most employees?", "employees_by_department"),
    ("What is the attendance rate?", "attendance_summary"),
    ("Which supplier has the best performance?", "supplier_performance"),
    ("What are the total procurement costs?", "procurement_summary"),
    ("Which purchase orders are delayed?", "delayed_purchase_orders"),
    ("Which purchase orders are still pending?", "pending_purchase_orders"),
    ("Give me a complete business performance analysis.", "business_overview"),
    ("What are the biggest business problems?", "business_recommendations"),
    ("Recommend actions to improve profitability.", "business_recommendations"),
    ("Generate an executive summary.", "business_overview"),
    ("What can you do?", "help"),
    ("Hello", "help"),
]


@pytest.mark.parametrize("question,expected_tool", ROUTING_CASES)
def test_intent_routing(toolkit, question, expected_tool):
    match = detect_intent(question, toolkit)
    assert match.tool == expected_tool, f"{question!r} routed to {match.tool} ({match.intent})"
    assert match.confidence > 0


def test_intent_entity_extraction(toolkit):
    match = detect_intent("Show me the top 3 products by units", toolkit)
    assert match.tool == "top_products"
    assert match.params["limit"] == 3
    assert match.params["metric"] == "units"

    match = detect_intent("What were the sales in Europe for Electronics?", toolkit)
    assert match.tool == "sales_summary"
    assert match.params["region"] == "Europe"
    assert match.params["category"] == "Electronics"

    match = detect_intent("What were the sales of Product B?", toolkit)
    assert match.tool == "sales_summary"
    assert match.params["product"] == "Product B"

    match = detect_intent("How many employees work in the Sales department?", toolkit)
    assert match.tool == "employees_by_department"
    assert match.params["department"] == "Sales"

    match = detect_intent("What is the average salary in Finance?", toolkit)
    assert match.tool == "salary_analysis"
    assert match.params["department"] == "Finance"

    match = detect_intent("Show delayed purchase orders from Supplier Two", toolkit)
    assert match.tool == "delayed_purchase_orders"
    assert match.params["supplier"] == "Supplier Two"

    match = detect_intent("What were the sales in 2025?", toolkit)
    assert match.tool == "sales_summary"
    assert match.params["start_date"] == "2025-01-01"
    # 2025 is the latest data year in the validation dataset, so the range runs to the anchor date.
    assert match.params["end_date"] == toolkit.anchor_date().isoformat()

    match = detect_intent("What were the sales in 2024?", toolkit)
    assert match.params["start_date"] == "2024-01-01"
    assert match.params["end_date"] == "2024-12-31"

    match = detect_intent("Show the top 5 customers in Europe", toolkit)
    assert match.tool == "top_customers"
    assert match.params["region"] == "Europe"
    assert match.params["limit"] == 5


@pytest.mark.parametrize(
    "text,reference,expected",
    [
        ("sales last 6 months", date(2026, 11, 30), (date(2026, 5, 31), date(2026, 11, 30))),
        ("last 12 months", date(2026, 11, 30), (date(2025, 12, 1), date(2026, 11, 30))),
        ("last 30 days", date(2026, 11, 30), (date(2026, 11, 1), date(2026, 11, 30))),
        ("last quarter", date(2026, 11, 30), (date(2026, 7, 1), date(2026, 9, 30))),
        ("this quarter", date(2026, 11, 30), (date(2026, 10, 1), date(2026, 11, 30))),
        ("this year", date(2026, 11, 30), (date(2026, 1, 1), date(2026, 11, 30))),
        ("last year", date(2026, 11, 30), (date(2025, 1, 1), date(2025, 12, 31))),
        ("in 2025", date(2026, 11, 30), (date(2025, 1, 1), date(2025, 12, 31))),
        ("Q1 2025", date(2026, 11, 30), (date(2025, 1, 1), date(2025, 3, 31))),
        ("since 2024", date(2026, 11, 30), (date(2024, 1, 1), date(2026, 11, 30))),
        ("between 2024 and 2025", date(2026, 11, 30), (date(2024, 1, 1), date(2025, 12, 31))),
        ("how are sales doing", date(2026, 11, 30), (None, None)),
    ],
)
def test_parse_date_range(text, reference, expected):
    assert parse_date_range(text, reference) == expected


# ---------------------------------------------------------------------------
# Offline Demo mode answers
# ---------------------------------------------------------------------------
ANSWER_CASES = [
    ("What are the total sales?", ["$820", "**3** orders", "$273", "32.9%"]),
    ("Which product generates the highest revenue?", ["Product B", "$420", "16.7%"]),
    ("Compare sales between regions.", ["North America", "$520", "Europe", "$300"]),
    ("Show monthly sales growth.", ["2024-06", "2025-02", "$300"]),
    ("Which products have low stock?", ["Product A", "5 units on hand vs reorder level 10"]),
    ("Which products are out of stock?", ["Product B", "0 units on hand"]),
    ("What is the total inventory value?", ["$1,250", "45 units", "3 SKUs"]),
    ("Which products need restocking?", ["Product B", "Product A", "$650"]),
    ("What is the company's net profit?", ["$40", "4.9%"]),
    ("Calculate the profit margin.", ["4.9%", "$40"]),
    ("What are the highest expenses?", ["$230", "Rent & Facilities", "$180"]),
    ("Show outstanding payments.", ["$300", "INV-2025-0002", "EuroTech GmbH"]),
    ("How many employees work in each department?", ["Sales", "2 employees", "Finance"]),
    ("What is the average salary?", ["$48,000", "3 employees", "$12,000 per month"]),
    ("Which department has the most employees?", ["Sales", "2 employees"]),
    ("Which supplier has the best performance?", ["Supplier One", "94/100", "grade A"]),
    ("What are the total procurement costs?", ["$730", "3 purchase orders"]),
    ("Which purchase orders are delayed?", ["PO-2025-0002", "Supplier Two", "$450"]),
    ("Give me a complete business performance analysis.", ["Executive business overview", "$820", "Product B", "$1,250", "3 employees", "$730"]),
    ("What are the biggest business problems?", ["Restock Product B", "Escalate delayed supplier deliveries", "Improve net profit margin"]),
    ("Recommend actions to improve profitability.", ["Improve net profit margin"]),
    ("Generate an executive summary.", ["Executive business overview", "$820"]),
]


@pytest.mark.parametrize("question,expected_substrings", ANSWER_CASES)
def test_offline_answers_use_verified_numbers(assistant, question, expected_substrings):
    response = assistant.ask(question)
    assert response.mode == "demo"
    assert response.is_demo
    assert response.notice == DEMO_NOTICE
    assert response.model is None
    assert response.tools_used
    assert response.results
    assert DEMO_NOTICE in response.answer
    for substring in expected_substrings:
        assert substring in response.answer, f"Missing {substring!r} in answer to {question!r}: {response.answer[:400]}"


def test_unknown_question_returns_capabilities(assistant):
    response = assistant.ask("What is the weather tomorrow?")
    assert response.mode == "demo"
    assert "could not map that question" in response.answer.lower()
    assert "What I can answer" in response.answer
    assert response.tools_used == ["help"]


def test_greeting_and_help(assistant):
    response = assistant.ask("Hello")
    assert "Hello!" in response.answer
    assert "AI Business Assistant" in response.answer
    response = assistant.ask("What can you do?")
    assert "What I can answer" in response.answer


def test_empty_and_too_long_questions_raise(assistant):
    with pytest.raises(ValueError):
        assistant.ask("")
    with pytest.raises(ValueError):
        assistant.ask("   ")
    with pytest.raises(ValueError):
        assistant.ask("sales " * 500)


def test_follow_up_question_uses_conversation_history(assistant):
    history = [
        {"role": "user", "content": "What are the total sales?"},
        {"role": "assistant", "content": "Total revenue was $820."},
    ]
    response = assistant.ask("and by region?", history)
    assert response.intent == "regions"
    assert response.tools_used == ["sales_by_region"]
    assert "North America" in response.answer


def test_assistant_result_matches_dashboard_analytics(assistant, validation_bi):
    response = assistant.ask("What are the total sales?")
    result = response.results[0]
    dashboard_revenue = validation_bi.sales_kpis()["revenue"]
    assert result.summary["revenue"] == dashboard_revenue == 820.0

    response = assistant.ask("What is the company's net profit?")
    assert response.results[0].summary["net_profit"] == validation_bi.finance_kpis()["net_profit"] == 40.0


# ---------------------------------------------------------------------------
# Toolkit behaviour and safety
# ---------------------------------------------------------------------------
def test_tool_registry_and_openai_schemas(toolkit):
    assert set(toolkit.tool_map) == set(TOOL_DEFINITIONS)
    assert len(toolkit.tool_map) >= 20
    tools = toolkit.openai_tools()
    assert len(tools) == len(TOOL_DEFINITIONS)
    for schema in tools:
        assert schema["type"] == "function"
        assert schema["function"]["name"] in TOOL_DEFINITIONS
        assert schema["function"]["parameters"]["type"] == "object"
        assert "description" in schema["function"]
    assert "execute_sql" not in toolkit.tool_map
    assert "run_sql" not in toolkit.tool_map


def test_toolkit_filters_unknown_parameters_and_tools(toolkit, validation_engine):
    result = toolkit.run("sales_summary", {"region": "Europe", "bogus_parameter": "ignored"})
    assert result.summary["revenue"] == 300.0
    assert "error" not in result.summary

    before = get_table_counts(validation_engine)["sales_orders"]
    blocked = toolkit.run("run_sql", {"sql": "DROP TABLE sales_orders"})
    assert blocked.summary["error"] == "unknown_tool"
    assert "do not have an analytics tool" in blocked.narrative
    assert get_table_counts(validation_engine)["sales_orders"] == before == 4


def test_tool_payload_is_json_serialisable(toolkit):
    result = toolkit.run("business_overview")
    payload = result.to_llm_payload()
    encoded = json.dumps(payload)
    assert len(encoded) > 100
    decoded = json.loads(encoded)
    assert decoded["tool"] == "business_overview"
    assert decoded["summary"]["kpis"]["sales"]["revenue"] == 820.0
    assert isinstance(decoded["table"], list)
    assert decoded["sources"]


def test_tools_return_consistent_verified_numbers(toolkit):
    assert toolkit.run("sales_summary").summary["revenue"] == 820.0
    assert toolkit.run("finance_summary").summary["net_profit"] == 40.0
    assert toolkit.run("inventory_summary").summary["inventory_value"] == 1250.0
    assert toolkit.run("hr_summary").summary["avg_salary"] == 48000.0
    assert toolkit.run("procurement_summary").summary["total_purchase_value"] == 730.0
    assert toolkit.run("outstanding_invoices").summary["outstanding"] == 300.0
    assert toolkit.run("supplier_performance").summary["best_supplier"] == "Supplier One"
    assert toolkit.run("restock_recommendations").summary["estimated_order_cost"] == 650.0
    assert toolkit.run("employees_by_department").summary["top_department"] == "Sales"
    assert toolkit.run("low_stock_products").summary["products"] == 1


def test_tool_date_filter_and_empty_scope(toolkit):
    result = toolkit.run("sales_summary", {"start_date": "2025-01-01", "end_date": "2025-12-31"})
    assert result.summary["revenue"] == 620.0
    assert result.summary["orders"] == 2

    empty = toolkit.run("sales_summary", {"start_date": "2030-01-01", "end_date": "2030-12-31"})
    assert empty.summary["revenue"] == 0.0
    assert "No sales records match this scope" in empty.narrative


# ---------------------------------------------------------------------------
# LLM integration (fake OpenAI-compatible client, no network)
# ---------------------------------------------------------------------------
class _FakeCompletions:
    def __init__(self, script):
        self.script = list(script)
        self.calls: list[dict] = []

    def create(self, **kwargs):
        # Copy the message list: the assistant appends tool messages to the same list between rounds.
        recorded = dict(kwargs)
        recorded["messages"] = list(kwargs.get("messages", []))
        self.calls.append(recorded)
        item = self.script.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class _FakeClient:
    def __init__(self, script):
        self.completions = _FakeCompletions(script)
        self.chat = SimpleNamespace(completions=self.completions)


def _fake_response(content: str | None = None, tool_calls: list | None = None):
    message = SimpleNamespace(content=content, tool_calls=tool_calls or [])
    return SimpleNamespace(choices=[SimpleNamespace(message=message)])


def _fake_tool_call(call_id: str, name: str, arguments: dict):
    return SimpleNamespace(
        id=call_id, type="function",
        function=SimpleNamespace(name=name, arguments=json.dumps(arguments)),
    )


def test_llm_availability_rules(validation_engine):
    assert ERPAssistant(validation_engine, api_key="", mode="auto").llm_available is False
    assert ERPAssistant(validation_engine, api_key="sk-test", mode="offline").llm_available is False
    assert ERPAssistant(validation_engine, api_key="sk-test", mode="auto").llm_available is True
    status = ERPAssistant(validation_engine, api_key="", mode="auto").status()
    assert status["mode"] == "demo" and status["llm_available"] is False
    online = ERPAssistant(validation_engine, api_key="sk-test", mode="auto", model="my-model").status()
    assert online["mode"] == "online" and "my-model" in online["label"]


def test_online_mode_function_calling_flow(validation_engine):
    fake = _FakeClient([
        _fake_response(tool_calls=[_fake_tool_call("call_1", "top_products", {"limit": 2})]),
        _fake_response(content="Revenue reached **$820** across 3 orders. **Product B** is the top product. Source: sales_orders."),
    ])
    assistant = ERPAssistant(validation_engine, client=fake, model="fake-model", mode="auto")
    response = assistant.ask("What are the total sales?")

    assert response.mode == "online"
    assert response.model == "fake-model"
    assert response.is_demo is False
    assert response.tools_used == ["sales_summary", "top_products"]
    assert response.results[0].summary["revenue"] == 820.0
    assert response.results[1].summary["top_product"] == "Product B"
    assert response.answer.startswith("Revenue reached **$820**")
    assert response.suggestions

    calls = fake.completions.calls
    assert len(calls) == 2
    first = calls[0]
    assert first["model"] == "fake-model"
    assert first["tool_choice"] == "auto"
    tool_names = {tool["function"]["name"] for tool in first["tools"]}
    assert {"sales_summary", "top_products", "inventory_summary"} <= tool_names
    system_contents = [message["content"] for message in first["messages"] if message["role"] == "system"]
    assert any("VERIFIED ANALYTICS RESULTS" in content for content in system_contents)
    assert any('"revenue": 820.0' in content for content in system_contents)
    assert first["messages"][-1] == {"role": "user", "content": "What are the total sales?"}

    second = calls[1]
    tool_messages = [message for message in second["messages"] if message["role"] == "tool"]
    assert len(tool_messages) == 1
    assert tool_messages[0]["tool_call_id"] == "call_1"
    assert "Product B" in tool_messages[0]["content"]
    assert '"tool": "top_products"' in tool_messages[0]["content"]


def test_online_mode_blocks_unknown_tool_call(validation_engine):
    fake = _FakeClient([
        _fake_response(tool_calls=[_fake_tool_call("call_bad", "execute_sql", {"sql": "DROP TABLE sales_orders"})]),
        _fake_response(content="I can only use validated analytics tools and cannot run raw SQL."),
    ])
    assistant = ERPAssistant(validation_engine, client=fake, model="fake-model", mode="auto")
    before = get_table_counts(validation_engine)["sales_orders"]
    response = assistant.ask("What are the total sales?")
    assert response.mode == "online"
    assert "execute_sql" in response.tools_used
    blocked = next(result for result in response.results if result.tool == "execute_sql")
    assert blocked.summary["error"] == "unknown_tool"
    assert get_table_counts(validation_engine)["sales_orders"] == before == 4


def test_online_failure_falls_back_to_verified_demo_answer(validation_engine):
    fake = _FakeClient([RuntimeError("simulated provider outage")])
    assistant = ERPAssistant(validation_engine, client=fake, model="fake-model", mode="auto")
    response = assistant.ask("What are the total sales?")
    assert response.mode == "demo-fallback"
    assert response.is_demo is True
    assert response.error == "RuntimeError: simulated provider outage"
    assert response.notice == FALLBACK_NOTICE
    assert FALLBACK_NOTICE in response.answer
    assert "$820" in response.answer
    assert response.results[0].summary["revenue"] == 820.0


def test_online_mode_greeting_without_tools(validation_engine):
    fake = _FakeClient([_fake_response(content="Hello! I can help you analyse sales, inventory, finance, HR and procurement.")])
    assistant = ERPAssistant(validation_engine, client=fake, model="fake-model", mode="auto")
    response = assistant.ask("Hello")
    assert response.mode == "online"
    assert "Hello!" in response.answer
    assert fake.completions.calls[0]["messages"][-1]["content"] == "Hello"
