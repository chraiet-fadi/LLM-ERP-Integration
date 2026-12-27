"""Prompt templates, suggested questions and LLM context builders."""
from __future__ import annotations

import json
from typing import Any

from config.settings import settings

SYSTEM_PROMPT = """You are the AI Business Assistant inside {app_name}, an ERP business intelligence platform for {company}.

You help managers and employees understand data across five ERP modules: Sales, Inventory, Finance, Human Resources and Procurement.

STRICT OPERATING RULES
1. NEVER invent, estimate, extrapolate or calculate business figures yourself. Every number you state must come from the verified analytics tool results supplied to you or returned by a tool you call.
2. The tools query the ERP database through validated Python/SQL functions. Do not write, request or simulate raw SQL. Never claim to have executed SQL.
3. Verified results may already be included in the conversation. Treat them as authoritative. Call additional tools only when the question needs data that is not already present.
4. If the requested data is missing or a result is empty, say so plainly and suggest a better-scoped question. Do not fill gaps with assumptions.
5. Amounts are in US dollars. Copy figures from tool results without recomputing or altering them.
6. Answer structure: (a) a direct answer in one or two sentences, (b) key figures as short bullets, (c) 1-3 practical recommendations explicitly labelled as suggestions. Keep it under 250 words unless the user asks for a complete business analysis or executive summary.
7. Forward-looking statements must be conditional ("if the trend continues", "this suggests"). Never present a prediction as a fact.
8. End with a short "Source:" line naming the ERP tables used (for example: sales_orders, sales_order_items, products).
9. The dataset is synthetic, generated for academic demonstration. Mention this only if the user asks about data provenance.
10. Be professional, concise and use Markdown. Do not mention internal tool names unless the user asks how the answer was produced."""

DEMO_NOTICE = (
    "Demo mode: no LLM API key is configured, so this answer was assembled directly from "
    "verified analytics tools that read the ERP database. No language model was called."
)

FALLBACK_NOTICE = "The LLM request failed, so the verified Demo-mode answer is shown instead."

ONLINE_FOOTER = "Verified analytics results were computed from the ERP database before this answer was generated."

SUGGESTED_QUESTIONS: dict[str, list[str]] = {
    "Sales": [
        "What are the total sales?",
        "Which product generates the highest revenue?",
        "Compare sales between regions.",
        "Show monthly sales growth.",
        "Who are our top customers?",
    ],
    "Inventory": [
        "Which products have low stock?",
        "Which products are out of stock?",
        "What is the total inventory value?",
        "Which products need restocking?",
    ],
    "Finance": [
        "What is the company's net profit?",
        "Calculate the profit margin.",
        "What are the highest expenses?",
        "Show outstanding payments.",
    ],
    "HR": [
        "How many employees work in each department?",
        "What is the average salary?",
        "Which department has the most employees?",
        "What is the attendance rate?",
    ],
    "Procurement": [
        "Which supplier has the best performance?",
        "What are the total procurement costs?",
        "Which purchase orders are delayed?",
        "Which purchase orders are still pending?",
    ],
    "Strategy": [
        "Give me a complete business performance analysis.",
        "What are the biggest business problems?",
        "Recommend actions to improve profitability.",
        "Generate an executive summary.",
    ],
}

HELP_ANSWER = """I am the **AI Business Assistant** for {company}. I translate natural-language questions into **validated analytics tools** that read the ERP database. I never guess numbers and I never execute raw SQL written by a language model.

**What I can answer**
- **Sales** - total revenue, average order value, top products, regional comparisons, monthly growth, top customers
- **Inventory** - stock levels, low-stock and out-of-stock products, inventory valuation, restocking needs
- **Finance** - revenue, expenses, net profit, profit margin, outstanding and overdue invoices
- **Human Resources** - headcount by department, salaries and payroll, attendance, recruitment
- **Procurement** - purchase spend, supplier performance, delayed and pending purchase orders
- **Strategy** - executive overview, key business problems and prioritised recommendations

**Example questions**
- "What are the total sales?"
- "Which products need restocking?"
- "What is the company's net profit?"
- "Which supplier has the best performance?"
- "What are the biggest business problems?"

Every answer is backed by figures calculated from actual database records; the *Verified data* panel shows the tables and calculations used."""


def help_answer() -> str:
    return HELP_ANSWER.format(company=settings.company_name)


def all_suggested_questions() -> list[str]:
    questions: list[str] = []
    for items in SUGGESTED_QUESTIONS.values():
        questions.extend(items)
    return questions


def format_results_context(results: list[Any]) -> str:
    """Serialise verified tool results into a compact JSON context block for the LLM."""
    payload = [result.to_llm_payload() for result in results]
    return (
        "VERIFIED ANALYTICS RESULTS (computed from the ERP database by validated tools; "
        "these figures are authoritative and must not be recomputed):\n"
        + json.dumps(payload, indent=2, default=str)
    )


def build_llm_messages(
    question: str,
    history: list[dict[str, Any]] | None,
    results: list[Any],
    intent: str | None = None,
) -> list[dict[str, Any]]:
    """Build the chat-completions message list, including verified tool context."""
    messages: list[dict[str, Any]] = [{
        "role": "system",
        "content": SYSTEM_PROMPT.format(app_name=settings.app_name, company=settings.company_name),
    }]
    for item in (history or [])[-6:]:
        role = item.get("role")
        content = item.get("content")
        if role in ("user", "assistant") and content:
            messages.append({"role": role, "content": str(content)[:4000]})

    if results:
        context = format_results_context(results)
        if intent:
            context += f"\n\nDetected user intent: {intent}."
    else:
        context = (
            "No analytics tool has been run yet for this question. Call the appropriate tool to retrieve "
            "verified data before answering. If the question is a greeting or asks about your capabilities, "
            "you may answer directly without a tool."
        )
    messages.append({"role": "system", "content": context})
    messages.append({"role": "user", "content": question})
    return messages
