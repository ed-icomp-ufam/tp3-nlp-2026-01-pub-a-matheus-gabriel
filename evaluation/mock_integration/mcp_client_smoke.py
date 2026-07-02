from __future__ import annotations

import asyncio
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.mcp_client import ALLOWED_TOOLS, ContentMCPClient, MCPContractError


async def main() -> None:
    client = ContentMCPClient("agent/mcp_config.example.json")
    await client.connect()
    topics = await client.list_topics()
    assert topics["discipline"]
    assert topics["corpus_hash"]
    assert len(topics["topics"]) >= 1

    query = await client.corpus_query("ciclo hidrológico", k=2)
    assert query["returned"] <= 2
    assert query["chunks"]
    chunk_id = query["chunks"][0]["chunk_id"]

    chunk = await client.get_chunk(chunk_id)
    assert chunk["chunk"]["chunk_id"] == chunk_id

    try:
        await client.corpus_query("", k=2)
    except MCPContractError as exc:
        assert exc.detail["code"] == "MALFORMED_QUERY"
    else:
        raise AssertionError("Erro MCP esperado para query vazia")

    called = {call["tool"] for call in client.tool_calls}
    assert called <= ALLOWED_TOOLS
    print("mcp_client_smoke ok", {"tools": sorted(called), "corpus_hash": topics["corpus_hash"]})


if __name__ == "__main__":
    asyncio.run(main())
