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


async def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        store = MemoryStore(Path(tmp) / "memory.sqlite")
        loop = TutorLoop(
            user_id="aluno-revisa",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=store,
        )
        await loop.setup()
        question = await loop.handle("Quero revisar ciclo hidrológico")
        question_state = loop.last_state or {}
        feedback = await loop.handle("Me avalie: não sei responder ciclo hidrológico")
        feedback_state = loop.last_state or {}
        counts = store.table_counts()
    assert question_state.get("skill") == "tutor-revisa"
    assert "Pergunta:" in question and "[S1]" in question
    assert feedback_state.get("skill") == "tutor-revisa"
    assert "Avaliação:" in feedback and "Lacunas percebidas:" in feedback
    assert counts["topic_mastery"] >= 1
    assert counts["frequent_doubts"] >= 1
    print("revisa_smoke ok", counts)


if __name__ == "__main__":
    asyncio.run(main())
