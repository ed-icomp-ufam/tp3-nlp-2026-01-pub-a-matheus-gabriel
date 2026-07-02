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


async def answer_with(store: MemoryStore, user_id: str) -> tuple[str, dict]:
    loop = TutorLoop(
        user_id=user_id,
        client=ContentMCPClient("agent/mcp_config.example.json"),
        memory_store=store,
    )
    await loop.setup()
    answer = await loop.handle("Explique precipitação")
    return answer, loop.last_state or {}


async def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        db_path = Path(tmp) / "memory.sqlite"
        store = MemoryStore(db_path)
        without, plain_state = await answer_with(store, "sem-memoria")

        store.set_pedagogical_level("com-memoria", "beginner")
        store.update_topic_mastery(
            "com-memoria",
            discipline="Fundamentos de Hidrologia",
            topic="precipitacao",
            mastery_level="low",
            evidence="smoke test",
        )
        store.register_frequent_doubt(
            "com-memoria",
            discipline="Fundamentos de Hidrologia",
            topic="precipitacao",
            doubt_summary="dificuldade recorrente com tipos de precipitação",
        )
        with_memory, memory_state = await answer_with(store, "com-memoria")
    assert without != with_memory
    assert "passos curtos" in with_memory or "Recomendação" in with_memory
    assert memory_state.get("memory_signals_used")
    assert plain_state.get("selected_evidence") and memory_state.get("selected_evidence")
    print("memory_influence_smoke ok", {"signals": memory_state.get("memory_signals_used")})


if __name__ == "__main__":
    asyncio.run(main())
