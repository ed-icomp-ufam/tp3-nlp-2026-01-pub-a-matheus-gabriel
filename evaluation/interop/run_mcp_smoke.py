"""Verificação mínima e reprodutível de um parceiro MCP da Fase 2."""

from __future__ import annotations

import asyncio
import json
import time
from datetime import UTC, datetime
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.mcp_client import ContentMCPClient


OUTPUT_PATH = Path("evaluation/interop/calculo2_b_g1/mcp_smoke.json")
QUERY = "Explique derivadas parciais para um aluno iniciante."
REQUIRED_CHUNK_FIELDS = {
    "chunk_id",
    "text",
    "source_url",
    "evaluator_score",
    "collected_at",
    "topics",
    "raw_content_hash",
    "discipline",
    "area",
    "corpus_hash",
}
UNUSABLE_TEXT_MARKERS = ("vector store indisponível", "conteúdo não disponível")


async def _timed_call(label: str, call) -> tuple[Any, dict[str, Any]]:
    started = time.perf_counter()
    data = await call()
    return data, {"tool": label, "ok": True, "latency_ms": round((time.perf_counter() - started) * 1000, 2)}


async def run() -> dict[str, Any]:
    client = ContentMCPClient()
    try:
        await client.connect()
        topics, topics_log = await _timed_call("list_topics", client.list_topics)
        query, query_log = await _timed_call(
            "corpus_query", lambda: client.corpus_query(QUERY, k=1, filters=None)
        )
        chunks = query.get("chunks", [])
        if not chunks:
            raise RuntimeError("corpus_query não retornou chunks")
        chunk_id = str(chunks[0]["chunk_id"])
        detail, detail_log = await _timed_call("get_chunk", lambda: client.get_chunk(chunk_id))
        chunk = detail.get("chunk", {})
        missing_fields = sorted(REQUIRED_CHUNK_FIELDS - set(chunk))
        text = str(chunk.get("text", ""))
        usable_text = bool(text.strip()) and not any(marker in text.lower() for marker in UNUSABLE_TEXT_MARKERS)

        return {
            "partner": {
                "name": "Cálculo II — B-G1",
                "repository": "https://github.com/NathaBarbosa/tp3-trilha-b-calculo2",
                "config": "agent/mcp_config.interop-calculo2.json",
            },
            "executed_at": datetime.now(UTC).isoformat(),
            "active_server": client.active_server,
            "result": "passed" if not missing_fields and usable_text else "failed",
            "checks": {
                "topics_discovered": len(topics.get("topics", [])),
                "discipline": topics.get("discipline"),
                "area": topics.get("area"),
                "corpus_hash": topics.get("corpus_hash"),
                "chunk_id": chunk_id,
                "source_url": chunk.get("source_url"),
                "required_chunk_fields_missing": missing_fields,
                "usable_text": usable_text,
            },
            "tool_calls": [topics_log, query_log, detail_log],
        }
    finally:
        await client.close()


def main() -> None:
    result = asyncio.run(run())
    OUTPUT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"MCP smoke test: {result['result']} → {OUTPUT_PATH}")
    if result["result"] != "passed":
        raise SystemExit(1)


if __name__ == "__main__":
    main()
