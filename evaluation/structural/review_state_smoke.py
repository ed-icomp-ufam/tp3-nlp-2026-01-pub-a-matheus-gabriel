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
    os.environ["TUTOR_LOG_PATH"] = str(Path(tempfile.gettempdir()) / "review_state_smoke.jsonl")
    with tempfile.TemporaryDirectory() as tmp:
        store = MemoryStore(Path(tmp) / "memory.sqlite")
        loop = TutorLoop(
            user_id="review-state-smoke",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=store,
        )
        await loop.setup()

        await loop.handle("Quero revisar ciclo hidrológico")
        pending = store.get_pending_review(loop.session_id)
        assert pending and pending["topic"] == "ciclo-hidrologico", pending

        await loop.handle("me relembra o que é hidrológico?")
        state = loop.last_state or {}
        assert state.get("skill") == "tutor-explica"
        assert state.get("pending_review_action") == "clarification"
        assert store.get_pending_review(loop.session_id)

        await loop.handle("O ciclo hidrológico é o movimento da água na Terra")
        state = loop.last_state or {}
        assert state.get("skill") == "tutor-revisa"
        assert state.get("pending_review_action") == "answer"
        assert store.get_pending_review(loop.session_id) is None
    print("review_state_smoke ok")


if __name__ == "__main__":
    asyncio.run(main())
