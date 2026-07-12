from __future__ import annotations

import asyncio
import csv
import json
from pathlib import Path
from typing import Any

from agent.mcp_client import ALLOWED_TOOLS
from evaluation.interop.run_structural import run_structural_suite
from evaluation.structural.appendix_a_cases import CASES


class FakeClient:
    def __init__(self) -> None:
        self.active_server = "b_p7_gladson"


class FakeLoop:
    def __init__(self, *, fail_on: int | None = None, disallowed_on: int | None = None, **kwargs: Any) -> None:
        self.kwargs = kwargs
        self.fail_on = fail_on
        self.disallowed_on = disallowed_on
        self.client = FakeClient()
        self.session_id = "same-session"
        self.last_state: dict[str, Any] = {}
        self.prompts: list[str] = []

    async def setup(self) -> None:
        return None

    async def handle(self, prompt: str) -> str:
        self.prompts.append(prompt)
        item_id = len(self.prompts)
        if self.fail_on == item_id:
            raise RuntimeError(f"item {item_id} failed")
        tool_calls = [
            {"tool": "list_topics", "args": {}, "ok": True, "latency_ms": 1},
            {"tool": "corpus_query", "args": {"query": prompt, "k": 5, "filters": None}, "ok": True, "latency_ms": 2},
            {"tool": "get_chunk", "args": {"chunk_id": f"chunk-{item_id}"}, "ok": True, "latency_ms": 3},
        ]
        if self.disallowed_on == item_id:
            tool_calls.append({"tool": "web_search", "args": {"q": "blocked"}, "ok": True, "latency_ms": 4})
        self.last_state = {
            "skill": "tutor-explica",
            "session_id": self.session_id,
            "active_server": "b_p7_gladson",
            "discipline": "Contabilidade I",
            "corpus_hash": "hash-bp7",
            "topics": {"area": "Ciências Contábeis", "corpus_hash": "hash-bp7"},
            "citations": [{"source_id": "S1", "chunk_id": f"chunk-{item_id}", "source_url": "https://example.org"}],
            "chunks": [{"chunk_id": f"chunk-{item_id}"}],
            "selected_evidence": [{"chunk_id": f"chunk-{item_id}"}],
            "tool_calls": tool_calls,
        }
        return f"resposta {item_id}"


def _factory(captured: list[FakeLoop], **factory_options: Any):
    def build(**kwargs: Any) -> FakeLoop:
        loop = FakeLoop(**kwargs, **factory_options)
        captured.append(loop)
        return loop

    return build


def test_structural_runner_preserves_case_order_same_session_and_isolation(tmp_path: Path) -> None:
    output = tmp_path / "structural"
    captured: list[FakeLoop] = []

    run = asyncio.run(
        run_structural_suite(
            config_path=tmp_path / "config.json",
            partner_id="b_p7",
            student_id="interop_b_p7_structural",
            output=output,
            memory_path=tmp_path / "memory" / "b_p7.sqlite",
            log_path=tmp_path / "logs" / "b_p7.jsonl",
            loop_factory=_factory(captured),
        )
    )

    assert captured[0].prompts == [case["prompt"] for case in CASES]
    assert captured[0].kwargs["student_id"] == "interop_b_p7_structural"
    assert captured[0].kwargs["memory_path"] == tmp_path / "memory" / "b_p7.sqlite"
    assert captured[0].kwargs["log_path"] == tmp_path / "logs" / "b_p7.jsonl"
    assert run["same_session"] is True
    assert run["session_ids"] == ["same-session"]
    assert run["items_executed"] == 10
    assert run["technical_success_count"] == 10
    assert run["disallowed_tool_calls"] == []


def test_structural_runner_generates_required_artifacts_and_blank_template(tmp_path: Path) -> None:
    output = tmp_path / "structural"

    asyncio.run(
        run_structural_suite(
            config_path=tmp_path / "config.json",
            partner_id="b_p7",
            student_id="interop_b_p7_structural",
            output=output,
            memory_path=tmp_path / "memory.sqlite",
            log_path=tmp_path / "tutor.jsonl",
            loop_factory=_factory([]),
        )
    )

    for name in ("run.json", "responses.jsonl", "mcp_calls.jsonl", "evaluation_template.csv", "summary.md"):
        assert (output / name).exists()

    responses = [json.loads(line) for line in (output / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    calls = [json.loads(line) for line in (output / "mcp_calls.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [row["order"] for row in responses] == list(range(1, 11))
    assert all(call["item_id"] in range(1, 11) for call in calls)
    assert all(call["tool"] in ALLOWED_TOOLS for call in calls)
    assert calls[1]["returned_chunk_ids"] == ["chunk-1"]

    rows = list(csv.DictReader((output / "evaluation_template.csv").open(encoding="utf-8")))
    assert [int(row["item_id"]) for row in rows] == list(range(1, 11))
    for row in rows:
        assert row["passed"] == ""
        assert row["evaluator"] == ""
        assert row["justification"] == ""
        assert row["citation_valid"] == ""
        assert row["notes"] == ""


def test_structural_runner_stops_on_intermediate_error_and_preserves_artifacts(tmp_path: Path) -> None:
    output = tmp_path / "structural"

    run = asyncio.run(
        run_structural_suite(
            config_path=tmp_path / "config.json",
            partner_id="b_p7",
            student_id="interop_b_p7_structural",
            output=output,
            memory_path=tmp_path / "memory.sqlite",
            log_path=tmp_path / "tutor.jsonl",
            loop_factory=_factory([], fail_on=4),
        )
    )

    assert run["items_executed"] == 4
    assert run["technical_success_count"] == 3
    assert run["technical_error_items"] == [4]
    responses = [json.loads(line) for line in (output / "responses.jsonl").read_text(encoding="utf-8").splitlines()]
    assert responses[-1]["item_id"] == 4
    assert responses[-1]["success"] is False
    assert responses[-1]["error"]["type"] == "RuntimeError"
    assert (output / "run.json").exists()


def test_structural_runner_reports_disallowed_tool_calls(tmp_path: Path) -> None:
    output = tmp_path / "structural"

    run = asyncio.run(
        run_structural_suite(
            config_path=tmp_path / "config.json",
            partner_id="b_p7",
            student_id="interop_b_p7_structural",
            output=output,
            memory_path=tmp_path / "memory.sqlite",
            log_path=tmp_path / "tutor.jsonl",
            loop_factory=_factory([], disallowed_on=2),
        )
    )

    assert len(run["disallowed_tool_calls"]) == 1
    assert run["disallowed_tool_calls"][0]["item_id"] == 2
    assert run["disallowed_tool_calls"][0]["tool"] == "web_search"
