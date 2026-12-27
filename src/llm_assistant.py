"""LLM-powered ERP business assistant with an offline Demo mode.

Workflow (matches the project methodology):
question -> intent detection -> module/tool selection -> validated analytics
tool -> actual database retrieval -> LLM contextual interpretation -> answer
with verified figures, recommendations and data sources.

The LLM only interprets tool output. It never writes or executes SQL, and every
number shown is computed by Python/SQL. If no API key is configured (or the
provider fails), the assistant returns a deterministic answer assembled from the
same verified tool results and clearly labels it as Demo mode.
"""
from __future__ import annotations

import json
import logging
import time
from dataclasses import dataclass, field
from typing import Any

from config.settings import settings
from database.connection import get_engine
from src.prompt_engineering import (
    DEMO_NOTICE,
    FALLBACK_NOTICE,
    all_suggested_questions,
    build_llm_messages,
)
from src.query_engine import IntentMatch, ToolResult, detect_intent
from src.tools import AnalyticsToolkit

logger = logging.getLogger(__name__)

MAX_QUESTION_LENGTH = 2000
MAX_TOOL_ROUNDS = 4


@dataclass
class AssistantResponse:
    answer: str
    mode: str
    model: str | None = None
    intent: str | None = None
    tools_used: list[str] = field(default_factory=list)
    results: list[ToolResult] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    latency_ms: int = 0
    error: str | None = None
    notice: str | None = None

    @property
    def is_demo(self) -> bool:
        return self.mode in ("demo", "demo-fallback")

    def to_dict(self) -> dict[str, Any]:
        return {
            "answer": self.answer,
            "mode": self.mode,
            "model": self.model,
            "intent": self.intent,
            "tools_used": self.tools_used,
            "suggestions": self.suggestions,
            "latency_ms": self.latency_ms,
            "notice": self.notice,
            "error": self.error,
        }


class ERPAssistant:
    def __init__(
        self,
        engine=None,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        mode: str | None = None,
        client: Any = None,
        toolkit: AnalyticsToolkit | None = None,
    ) -> None:
        self.engine = engine or get_engine()
        self.api_key = settings.openai_api_key if api_key is None else api_key
        self.base_url = settings.openai_base_url if base_url is None else base_url
        self.model = model or settings.llm_model
        self.mode = (mode or settings.llm_mode or "auto").strip().lower()
        self.toolkit = toolkit or AnalyticsToolkit(self.engine)
        self._client = client
        self.temperature = settings.llm_temperature
        self.max_tokens = settings.llm_max_tokens

    # ---------------------------------------------------------------- status
    @property
    def llm_available(self) -> bool:
        if self.mode == "offline":
            return False
        return self._client is not None or bool(self.api_key)

    def status(self) -> dict[str, Any]:
        if self.llm_available:
            return {
                "llm_available": True,
                "mode": "online",
                "model": self.model,
                "label": f"LLM online - {self.model}",
                "notice": None,
            }
        return {
            "llm_available": False,
            "mode": "demo",
            "model": None,
            "label": "Demo mode - no LLM API key",
            "notice": DEMO_NOTICE,
        }

    # ------------------------------------------------------------------ ask
    def ask(self, question: str, history: list[dict[str, Any]] | None = None) -> AssistantResponse:
        if not isinstance(question, str) or not question.strip():
            raise ValueError("Please enter a question.")
        question = question.strip()
        if len(question) > MAX_QUESTION_LENGTH:
            raise ValueError(f"Question is too long (maximum {MAX_QUESTION_LENGTH} characters).")

        started = time.perf_counter()
        match = self._detect(question, history)
        if not self.llm_available:
            return self._demo_response(question, match, started, mode="demo", notice=DEMO_NOTICE)
        try:
            return self._online_response(question, history or [], match, started)
        except Exception as exc:  # network/API/credential errors -> transparent fallback
            logger.exception("LLM request failed; falling back to Demo mode")
            return self._demo_response(
                question, match, started, mode="demo-fallback", notice=FALLBACK_NOTICE,
                error=f"{type(exc).__name__}: {exc}",
            )

    # ------------------------------------------------------------- internals
    def _detect(self, question: str, history: list[dict[str, Any]] | None) -> IntentMatch:
        match = detect_intent(question, self.toolkit)
        if match.intent == "fallback" and history:
            previous = None
            for item in reversed(history):
                if item.get("role") == "user" and item.get("content"):
                    previous = str(item["content"])
                    break
            if previous:
                retry = detect_intent(f"{previous} {question}", self.toolkit)
                if retry.intent != "fallback":
                    return retry
        return match

    def _demo_response(
        self,
        question: str,
        match: IntentMatch,
        started: float,
        mode: str = "demo",
        notice: str | None = None,
        error: str | None = None,
    ) -> AssistantResponse:
        result = self.toolkit.run(match.tool, match.params)
        answer = result.narrative
        if match.intent == "fallback":
            answer = (
                "I could not map that question to one of the ERP analytics tools, so here is what I can help with instead.\n\n"
                + answer
            )
        if notice:
            answer = answer.rstrip() + f"\n\n---\n*{notice}*"
        suggestions = result.follow_ups or all_suggested_questions()[:4]
        return AssistantResponse(
            answer=answer, mode=mode, model=None,
            intent=match.intent, tools_used=[result.tool], results=[result],
            suggestions=suggestions,
            latency_ms=int((time.perf_counter() - started) * 1000),
            error=error, notice=notice,
        )

    def _get_client(self):
        if self._client is not None:
            return self._client
        from openai import OpenAI

        kwargs: dict[str, Any] = {
            "api_key": self.api_key,
            "timeout": settings.llm_timeout,
            "max_retries": 1,
        }
        if self.base_url:
            kwargs["base_url"] = self.base_url
        self._client = OpenAI(**kwargs)
        return self._client

    def _online_response(
        self,
        question: str,
        history: list[dict[str, Any]],
        match: IntentMatch,
        started: float,
    ) -> AssistantResponse:
        results: list[ToolResult] = []
        if match.tool and match.intent != "fallback":
            results.append(self.toolkit.run(match.tool, match.params))

        messages = build_llm_messages(
            question, history, results, match.intent if match.intent != "fallback" else None
        )
        client = self._get_client()
        tools = self.toolkit.openai_tools()
        final_content = ""

        for _ in range(MAX_TOOL_ROUNDS):
            response = client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                tool_choice="auto",
                temperature=self.temperature,
                max_tokens=self.max_tokens,
            )
            message = response.choices[0].message
            tool_calls = getattr(message, "tool_calls", None) or []
            if not tool_calls:
                final_content = (getattr(message, "content", None) or "").strip()
                break

            messages.append({
                "role": "assistant",
                "content": getattr(message, "content", None) or "",
                "tool_calls": [
                    {
                        "id": call.id,
                        "type": "function",
                        "function": {"name": call.function.name, "arguments": call.function.arguments or "{}"},
                    }
                    for call in tool_calls
                ],
            })
            for call in tool_calls:
                name = call.function.name
                try:
                    arguments = json.loads(call.function.arguments or "{}")
                except (json.JSONDecodeError, TypeError):
                    arguments = {}
                if not isinstance(arguments, dict):
                    arguments = {}
                tool_result = self.toolkit.run(name, arguments)
                if not any(existing.tool == tool_result.tool and existing.summary == tool_result.summary for existing in results):
                    results.append(tool_result)
                messages.append({
                    "role": "tool",
                    "tool_call_id": call.id,
                    "content": json.dumps(tool_result.to_llm_payload(), default=str),
                })

        if not final_content:
            if results:
                final_content = results[0].narrative
            else:
                final_content = self.toolkit.help().narrative
                if not results:
                    results.append(self.toolkit.help())

        suggestions: list[str] = []
        for result in results:
            for item in result.follow_ups:
                if item not in suggestions:
                    suggestions.append(item)
        if not suggestions:
            suggestions = all_suggested_questions()[:4]

        return AssistantResponse(
            answer=final_content, mode="online", model=self.model,
            intent=match.intent, tools_used=[result.tool for result in results],
            results=results, suggestions=suggestions[:4],
            latency_ms=int((time.perf_counter() - started) * 1000),
        )
