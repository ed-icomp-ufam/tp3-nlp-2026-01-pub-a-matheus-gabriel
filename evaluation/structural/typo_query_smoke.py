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
    os.environ["TUTOR_LOG_PATH"] = str(Path(tempfile.gettempdir()) / "typo_query_smoke.jsonl")
    with tempfile.TemporaryDirectory() as tmp:
        loop = TutorLoop(
            user_id="typo-smoke",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
        )
        await loop.setup()
        cases = [
            ("O que é precepitação?", "tutor-explica", "chunk-0003"),
            ("gostaria de revisar o conceito de preciptação", "tutor-revisa", "chunk-0003"),
            ("O que é baxia hidrográfica?", "tutor-explica", "chunk-0005"),
        ]
        for text, skill, first_chunk in cases:
            await loop.handle(text)
            state = loop.last_state or {}
            chunks = [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])]
            assert state.get("skill") == skill, (text, state.get("skill"))
            assert chunks and chunks[0] == first_chunk, (text, chunks, state.get("topic_context"))
            assert state.get("input_corrections") or state.get("topic_context", {}).get("topic_id")
    print("typo_query_smoke ok")


if __name__ == "__main__":
    asyncio.run(main())
