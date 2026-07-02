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
        loop = TutorLoop(
            user_id="aluno-simulado",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
        )
        await loop.setup()
        objective = await loop.handle(
            "Modo ENADE: sobre ciclo hidrológico, escolha a alternativa correta. "
            "a) envolve evaporação e precipitação b) é teoria musical"
        )
        objective_state = loop.last_state or {}
        discursive = await loop.handle("Responda como prova: explique precipitação.")
        discursive_state = loop.last_state or {}
    assert objective_state.get("skill") == "tutor-simulado"
    assert "Alternativa:" in objective and "Justificativa curta:" in objective and "[S1]" in objective
    assert discursive_state.get("skill") == "tutor-simulado"
    assert discursive.startswith("Resposta:") and "[S1]" in discursive
    print("simulado_smoke ok")


if __name__ == "__main__":
    asyncio.run(main())
