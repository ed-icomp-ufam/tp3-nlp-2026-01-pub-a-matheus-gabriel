from __future__ import annotations

import asyncio
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore


async def main() -> None:
    os.environ["TUTOR_USE_LLM"] = "0"
    os.environ["TUTOR_USE_INTENT_LLM"] = "0"
    os.environ["TUTOR_LOG_PATH"] = str(Path(tempfile.gettempdir()) / "session_context_smoke.jsonl")
    with tempfile.TemporaryDirectory() as tmp:
        loop = TutorLoop(
            user_id="session-context-smoke",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
        )
        await loop.setup()
        await loop.handle("Explique ciclo hidrológico")
        await loop.handle("Como funciona esse negócio?")
        state = loop.last_state or {}
        chunks = [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])]
        assert state.get("skill") == "tutor-explica"
        assert state.get("topic_context", {}).get("source") == "session", state.get("topic_context")
        assert chunks and chunks[0] == "chunk-0001", chunks
    print("session_context_smoke ok")


if __name__ == "__main__":
    asyncio.run(main())
