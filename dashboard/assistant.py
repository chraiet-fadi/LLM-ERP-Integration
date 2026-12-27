"""AI Business Assistant page."""
from __future__ import annotations

from datetime import date
from typing import Any

import pandas as pd
import streamlit as st

from config.settings import settings
from dashboard import components as ui
from src.llm_assistant import AssistantResponse, ERPAssistant
from src.prompt_engineering import SUGGESTED_QUESTIONS, all_suggested_questions, help_answer

WELCOME_SUGGESTIONS = [
    "What are the total sales?",
    "Which products need restocking?",
    "What is the company's net profit?",
    "Give me a complete business performance analysis.",
]


def _welcome_message() -> dict[str, Any]:
    return {
        "role": "assistant",
        "content": (
            "Welcome to your ERP copilot. I turn natural-language questions into validated analytics over the ERP database "
            "and answer with verified figures, recommendations and data sources.\n\n" + help_answer()
        ),
        "response": None,
        "suggestions": WELCOME_SUGGESTIONS,
        "welcome": True,
    }


def _conversation_markdown() -> bytes:
    lines = ["# ERP Assistant Conversation", "", f"Exported: {date.today().isoformat()}", ""]
    for message in st.session_state.get("chat_messages", []):
        if message.get("welcome"):
            continue
        role = "User" if message["role"] == "user" else "Assistant"
        lines.extend([f"## {role}", "", message.get("content", ""), ""])
        response: AssistantResponse | None = message.get("response")
        if response is not None:
            lines.append(
                f"*Mode: {response.mode} · intent: {response.intent} · tools: {', '.join(response.tools_used) or 'none'} · "
                f"latency: {response.latency_ms} ms*"
            )
            lines.append("")
    return "\n".join(lines).encode("utf-8")


def _ask(assistant: ERPAssistant, question: str) -> None:
    messages = st.session_state.chat_messages
    history = [
        {"role": message["role"], "content": message["content"]}
        for message in messages
        if message.get("role") in ("user", "assistant") and not message.get("welcome")
    ]
    messages.append({"role": "user", "content": question})
    with st.spinner("Retrieving ERP data with validated analytics tools..."):
        try:
            response = assistant.ask(question, history)
            messages.append({
                "role": "assistant",
                "content": response.answer,
                "response": response,
                "suggestions": response.suggestions,
            })
        except Exception as exc:  # validation errors and unexpected failures
            messages.append({
                "role": "assistant",
                "content": f"I could not process that question: {exc}",
                "response": None,
                "suggestions": WELCOME_SUGGESTIONS,
                "error": str(exc),
            })
    st.rerun()


def _format_result_table(result, index: int, message_index: int) -> None:
    if result.table is None or result.table.empty:
        return
    st.markdown(f"**{result.table_title or result.title}**")
    table = result.table.head(12).copy()
    table.columns = [str(column).replace("_", " ").title() for column in table.columns]
    config: dict[str, Any] = {}
    for column in table.columns:
        lower = column.lower()
        if "pct" in lower or lower.endswith("rate") or "margin" in lower or "share" in lower:
            config[column] = st.column_config.NumberColumn(column, format="%.1f%%")
        elif any(token in lower for token in ("revenue", "profit", "value", "cost", "amount", "spend", "salary", "balance", "aov", "payroll")):
            config[column] = st.column_config.NumberColumn(column, format="dollar")
    st.dataframe(table, width="stretch", hide_index=True, column_config=config, key=f"chat_table_{message_index}_{index}")
    if len(result.table) > 12:
        st.caption(f"Showing the first 12 of {len(result.table):,} rows.")


def _render_message(message: dict[str, Any], message_index: int) -> None:
    with st.chat_message(message["role"]):
        st.markdown(message.get("content", ""))
        response: AssistantResponse | None = message.get("response")
        if response is not None:
            if response.mode == "online":
                mode_text = f"LLM online · {response.model}"
                mode_tone = "online"
            elif response.mode == "demo-fallback":
                mode_text = "Demo fallback · verified analytics"
                mode_tone = "demo"
            else:
                mode_text = "Demo mode · verified analytics"
                mode_tone = "demo"
            meta = (
                f'{ui.pill(mode_text, mode_tone)}'
                f'<span class="meta-text">intent: {response.intent} · tools: {", ".join(response.tools_used) or "none"} · {response.latency_ms} ms</span>'
            )
            st.markdown(f'<div class="chat-meta">{meta}</div>', unsafe_allow_html=True)
            if response.results:
                with st.expander("Verified data & calculations", expanded=False):
                    for result_index, result in enumerate(response.results):
                        _format_result_table(result, result_index, message_index)
                        if result.chart:
                            ui.chart_from_spec(result.chart, key=f"chat_chart_{message_index}_{result_index}")
                        if result.sources:
                            st.caption("Source tables: " + ", ".join(result.sources))
            if response.error:
                with st.expander("Technical details"):
                    st.code(response.error)
        if message.get("error") and response is None:
            st.error(message["error"])

        suggestions = message.get("suggestions") or []
        if suggestions:
            st.markdown('<div class="suggestion-label">Suggested follow-ups</div>', unsafe_allow_html=True)
            visible = suggestions[:4]
            for start in range(0, len(visible), 2):
                row_items = visible[start:start + 2]
                cols = st.columns(2, gap="small")
                for column, suggestion in zip(cols, row_items):
                    with column:
                        if st.button(suggestion, key=f"chat_sugg_{message_index}_{suggestion[:24]}", width="stretch"):
                            st.session_state["pending_question"] = suggestion
                            st.rerun()


def render() -> None:
    assistant = ERPAssistant()
    status = assistant.status()
    st.session_state.setdefault("chat_messages", [_welcome_message()])

    auto_question = st.query_params.get("ask")
    if auto_question and not st.session_state.get("_auto_asked"):
        st.session_state["_auto_asked"] = True
        st.session_state["pending_question"] = str(auto_question)
        st.rerun()

    head_left, head_right = st.columns([4.4, 1.5], vertical_alignment="center")
    with head_left:
        ui.page_header(
            "Intelligence / AI Assistant",
            "AI Business Assistant",
            "Ask questions in natural language. Every number is computed from ERP records by validated tools - the language model never invents data.",
        )
    with head_right:
        tone = "online" if status["llm_available"] else "demo"
        st.markdown(f'<div style="text-align:right">{ui.pill(status["label"], tone)}</div>', unsafe_allow_html=True)

    if status["llm_available"]:
        ui.insight(
            "LLM online",
            f"The assistant uses <b>{settings.llm_model}</b> to interpret verified analytics results. "
            "Questions are mapped to validated tools first; the model only explains the returned figures and never executes SQL.",
            tone="success", icon_name="shield",
        )
    else:
        ui.insight(
            "Demo mode is active",
            "No LLM API key is configured, so answers are assembled directly from the verified analytics tools that read the ERP database. "
            "Add <code>OPENAI_API_KEY</code> to <code>.env</code> (and restart the app) to enable LLM interpretation; the underlying data and numbers stay the same.",
            tone="warn", icon_name="shield",
        )

    pending = st.session_state.pop("pending_question", None)
    if pending:
        _ask(assistant, pending)

    chat_col, side_col = st.columns([2.55, 1], gap="large")
    with chat_col:
        for index, message in enumerate(st.session_state.chat_messages):
            _render_message(message, index)
    with side_col:
        with st.container(border=True):
            st.markdown('<div class="section-title-sm">Try asking</div>', unsafe_allow_html=True)
            module = st.selectbox("Question area", list(SUGGESTED_QUESTIONS.keys()), key="assistant_module", label_visibility="collapsed")
            for index, question in enumerate(SUGGESTED_QUESTIONS[module][:4]):
                if st.button(question, key=f"assistant_side_{module}_{index}", width="stretch"):
                    st.session_state["pending_question"] = question
                    st.rerun()
        with st.container(border=True):
            st.markdown('<div class="section-title-sm">How answers are built</div>', unsafe_allow_html=True)
            steps = [
                ("Intent", "The question is classified into an ERP module and tool."),
                ("Validated tool", "Python and SQL read the actual database records."),
                ("Verified figures", "KPIs and tables are computed by the analytics engine."),
                ("Interpretation", "The LLM (or Demo templates) explains the results."),
                ("Recommendations", "Rule-based next steps with evidence and sources."),
            ]
            flow_html = "".join(
                f'<div class="flow-step"><div class="flow-num">{index + 1}</div><div class="flow-text"><b>{title}.</b> {text}</div></div>'
                for index, (title, text) in enumerate(steps)
            )
            st.markdown(flow_html, unsafe_allow_html=True)
        with st.container(border=True):
            st.markdown('<div class="section-title-sm">Conversation</div>', unsafe_allow_html=True)
            st.download_button(
                "Download conversation", data=_conversation_markdown(), file_name="assistant_conversation.md",
                mime="text/markdown", key="assistant_download", width="stretch",
            )
            if st.button("Clear conversation", key="assistant_clear", width="stretch"):
                st.session_state.chat_messages = [_welcome_message()]
                st.rerun()
            st.caption("Conversations live in this browser session only. Questions and answers are not sent anywhere in Demo mode.")

    question = st.chat_input("Ask about sales, inventory, finance, HR or procurement...")
    if question:
        _ask(assistant, question)
