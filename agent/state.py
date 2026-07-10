"""Tutor state shared by LangGraph nodes."""

from __future__ import annotations

from typing import Any, TypedDict


class TutorState(TypedDict, total=False):
    user_id: str
    session_id: str | None
    user_input: str
    skill: str
    intent: str
    intent_source: str
    memory: dict[str, Any]
    session_context: dict[str, Any]
    topic_context: dict[str, Any]
    topic_hint: str
    pending_review: dict[str, Any] | None
    pending_review_action: str
    normalized_input: str
    input_corrections: list[str]
    topics: dict[str, Any]
    discipline: str | None
    active_server: str | None
    queries: list[str]
    chunks: list[dict[str, Any]]
    selected_evidence: list[dict[str, Any]]
    prompt: list[dict[str, str]]
    answer: str
    answer_origin: str
    citations: list[dict[str, Any]]
    corpus_hash: str | None
    errors: list[str]
    tool_calls: list[dict[str, Any]]
    model: dict[str, Any]
    temperature: int
    started_at: str
    latency_ms: int
    memory_signals_used: list[str]
    seed: int | None


def make_initial_state(user_id: str, user_input: str, session_id: str | None = None) -> TutorState:
    return {
        "user_id": user_id,
        "session_id": session_id,
        "user_input": user_input,
        "skill": "",
        "intent": "",
        "intent_source": "",
        "memory": {},
        "session_context": {},
        "topic_context": {},
        "topic_hint": "",
        "pending_review": None,
        "pending_review_action": "none",
        "normalized_input": "",
        "input_corrections": [],
        "topics": {},
        "discipline": None,
        "active_server": None,
        "queries": [],
        "chunks": [],
        "selected_evidence": [],
        "prompt": [],
        "answer": "",
        "answer_origin": "",
        "citations": [],
        "corpus_hash": None,
        "errors": [],
        "tool_calls": [],
        "model": {},
        "temperature": 0,
        "latency_ms": 0,
        "memory_signals_used": [],
        "seed": None,
    }
