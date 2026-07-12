from __future__ import annotations

import json
import asyncio
from pathlib import Path
from typing import Any

import pytest

from evaluation.interop.smoke_test import run_smoke, validate_chunk_metadata


VALID_CHUNK = {
    "chunk_id": "chunk-1",
    "text": "Conteudo de teste.",
    "source_url": "https://example.org/source",
    "evaluator_score": 0.9,
    "collected_at": "2026-07-01T00:00:00Z",
    "topics": ["topico"],
    "raw_content_hash": "abc123",
    "discipline": "Disciplina",
    "corpus_hash": "hash123",
}


class FakeClient:
    def __init__(self, config_path: str | Path) -> None:
        self.config_path = Path(config_path)
        self.active_server = "fake-server"
        self.config = {
            "active_server": "fake-server",
            "servers": [{"name": "fake-server", "transport": "stdio"}],
        }
        self.available_tools = ["get_chunk", "list_topics", "corpus_query", "extra_tool"]
        self._client: object | None = object()

    async def connect(self) -> None:
        return None

    async def list_topics(self) -> dict[str, Any]:
        return {
            "discipline": "Disciplina",
            "area": "Area",
            "corpus_hash": "hash123",
            "topics": [{"topic_id": "topico", "name": "Topico"}],
        }

    async def corpus_query(self, query: str, k: int = 5, filters: dict[str, Any] | None = None) -> dict[str, Any]:
        return {"query": query, "k": k, "filters": filters or {}, "corpus_hash": "hash123", "chunks": [VALID_CHUNK]}

    async def get_chunk(self, chunk_id: str) -> dict[str, Any]:
        return {"chunk": dict(VALID_CHUNK, chunk_id=chunk_id)}


class FailingClient(FakeClient):
    async def connect(self) -> None:
        raise RuntimeError("boom")


def test_validate_chunk_metadata_accepts_required_contract_fields() -> None:
    ok, missing = validate_chunk_metadata(VALID_CHUNK)

    assert ok
    assert missing == []


def test_validate_chunk_metadata_reports_missing_fields() -> None:
    ok, missing = validate_chunk_metadata({"chunk_id": "x"})

    assert not ok
    assert set(missing) == {
        "source",
        "evaluator_score",
        "collected_at",
        "topics",
        "raw_content_hash",
        "discipline_or_area",
        "corpus_hash",
    }


def test_smoke_test_generates_artifacts(tmp_path: Path) -> None:
    output = tmp_path / "smoke"

    result = asyncio.run(
        run_smoke(
            config_path=tmp_path / "config.json",
            partner_id="fake",
            query="consulta",
            output=output,
            client_factory=FakeClient,
        )
    )

    assert result["success"] is True
    assert result["required_tools_present"] is True
    assert result["round_trip_success"] is True
    assert result["metadata_complete"] is True
    assert (output / "result.json").exists()
    assert (output / "calls.jsonl").exists()
    assert (output / "summary.md").exists()

    saved = json.loads((output / "result.json").read_text(encoding="utf-8"))
    assert saved["partner_id"] == "fake"
    assert saved["returned_chunk_id"] == "chunk-1"
    calls = (output / "calls.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line)["tool"] for line in calls] == ["connect", "list_topics", "corpus_query", "get_chunk"]


def test_smoke_test_writes_artifacts_and_closes_on_error(tmp_path: Path) -> None:
    output = tmp_path / "smoke"
    clients: list[FailingClient] = []

    def factory(config_path: str | Path) -> FailingClient:
        client = FailingClient(config_path)
        clients.append(client)
        return client

    result = asyncio.run(
        run_smoke(
            config_path=tmp_path / "config.json",
            partner_id="fake",
            query="consulta",
            output=output,
            client_factory=factory,
        )
    )

    assert result["success"] is False
    assert result["errors"]
    assert clients[0]._client is None
    assert (output / "result.json").exists()
    assert (output / "calls.jsonl").exists()
    assert (output / "summary.md").exists()
