"""Append-only JSONL logging for tutor executions."""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path
from typing import Any


DEFAULT_LOG_PATH = Path("evaluation/structural/tutor_runs.jsonl")


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def default_log_path() -> Path:
    return Path(os.getenv("TUTOR_LOG_PATH", str(DEFAULT_LOG_PATH)))


def append_jsonl(record: dict[str, Any], path: str | Path | None = None) -> Path:
    target = Path(path) if path else default_log_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("a", encoding="utf-8") as f:
        f.write(json.dumps(record, ensure_ascii=False, sort_keys=True) + "\n")
    return target


def execution_record(state: dict[str, Any]) -> dict[str, Any]:
    return {
        "timestamp": utc_now(),
        "user_id": state.get("user_id"),
        "skill": state.get("skill"),
        "intent": state.get("intent"),
        "intent_source": state.get("intent_source"),
        "pending_review_action": state.get("pending_review_action"),
        "input": state.get("user_input"),
        "normalized_input": state.get("normalized_input"),
        "input_corrections": state.get("input_corrections", []),
        "active_server": state.get("active_server"),
        "discipline": state.get("discipline"),
        "corpus_hash": state.get("corpus_hash"),
        "tool_calls": state.get("tool_calls", []),
        "queries": state.get("queries", []),
        "topic_context": state.get("topic_context", {}),
        "chunks_returned": len(state.get("chunks", [])),
        "chunks_used": [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])],
        "citations": state.get("citations", []),
        "answer": state.get("answer"),
        "answer_origin": state.get("answer_origin"),
        "latency_ms": state.get("latency_ms"),
        "model": state.get("model", {}),
        "temperature": state.get("temperature", 0),
        "errors": state.get("errors", []),
        "memory_signals_used": state.get("memory_signals_used", []),
        "seed": state.get("seed"),
    }
