from __future__ import annotations

import asyncio
import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore


async def run_once(tmp: str) -> dict:
    loop = TutorLoop(
        user_id="aluno-repro",
        client=ContentMCPClient(),
        memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
    )
    await loop.setup()
    await loop.handle("Explique o ciclo hidrológico")
    state = loop.last_state or {}
    return {
        "skill": state.get("skill"),
        "queries": state.get("queries"),
        "chunks": [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])],
        "citations": [citation.get("source_id") for citation in state.get("citations", [])],
    }


async def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp1, tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp2:
        first = await run_once(tmp1)
        second = await run_once(tmp2)
    assert first == second, (first, second)
    print("reproducibility_smoke ok", first)


if __name__ == "__main__":
    asyncio.run(main())
