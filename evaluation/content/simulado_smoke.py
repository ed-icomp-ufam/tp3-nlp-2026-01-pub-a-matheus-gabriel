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
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        loop = TutorLoop(
            user_id="aluno-simulado",
            client=ContentMCPClient(),
            memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
        )
        await loop.setup()
        objective = await loop.handle(
            "Modo ENADE: sobre ciclo hidrologico, escolha a alternativa correta. "
            "a) envolve evaporacao e precipitacao b) e teoria musical"
        )
        objective_state = loop.last_state or {}
        enade_objective = await loop.handle(
            "Modo ENADE: pergunta sobre o assunto ciclo hidrologico, com opcoes "
            "A) A evaporacao ocorre apenas nos oceanos, sendo irrelevante em rios, lagos e solos umidos. "
            "B) A transpiracao das plantas nao participa do ciclo hidrologico, pois envolve apenas organismos vivos. "
            "C) A precipitacao corresponde ao retorno da agua da atmosfera para a superficie terrestre, podendo ocorrer na forma de chuva, neve ou granizo. "
            "D) A infiltracao impede completamente o escoamento superficial da agua. "
            "E) A condensacao e o processo pelo qual a agua liquida se transforma diretamente em vapor."
        )
        enade_state = loop.last_state or {}
        discursive = await loop.handle("Questao discursiva: explique precipitacao.")
        discursive_state = loop.last_state or {}
    assert objective_state.get("skill") == "tutor-simulado"
    assert "Alternativa:" in objective and "Justificativa curta:" in objective and "[S1]" in objective
    assert enade_state.get("skill") == "tutor-simulado"
    assert "Alternativa: C" in enade_objective
    assert discursive_state.get("skill") == "tutor-simulado"
    assert discursive.startswith("Resposta:") and "[S1]" in discursive
    print("simulado_smoke ok")


if __name__ == "__main__":
    asyncio.run(main())
