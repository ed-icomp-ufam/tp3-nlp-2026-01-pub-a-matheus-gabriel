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
from agent.prompts import deterministic_revisa_answer


EVIDENCE = [
    {
        "source_id": "S1",
        "source_url": "https://exemplo.org/hidrologia/ciclo-hidrologico",
        "text": "O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento.",
        "topics": ["ciclo-hidrologico"],
    }
]
SESSION_CONTEXT = {
    "pending_review": {
        "topic": "ciclo-hidrologico",
        "question": "Explique, com suas palavras, o conceito de ciclo hidrológico.",
        "expected_points": [
            "movimento contínuo da água",
            "evaporação",
            "condensação",
            "precipitação",
            "infiltração",
            "escoamento superficial",
            "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento",
        ],
    }
}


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
        feedback = await loop.handle("Resposta errada: é só chuva")
        feedback_state = loop.last_state or {}
        counts = store.table_counts()
    assert question_state.get("skill") == "tutor-revisa"
    assert "Pergunta:" in question and "[S1]" not in question
    assert feedback_state.get("skill") == "tutor-revisa"
    assert "Avaliação:" in feedback and "Resposta esperada:" in feedback and "Próximo passo:" in feedback
    assert "Sua resposta foi comparada" not in feedback and "pontos esperados" not in feedback.lower()
    assert counts["topic_mastery"] >= 1
    assert counts["frequent_doubts"] >= 1

    partial = deterministic_revisa_answer(
        "é o movimento contínuo da água com evaporação, condensação, precipitação e escoamento",
        EVIDENCE,
        {},
        session_context=SESSION_CONTEXT,
        pending_review_action="answer",
        topic_context={"topic_name": "Ciclo Hidrológico"},
    )
    complete = deterministic_revisa_answer(
        "é o movimento contínuo da água com evaporação, condensação, precipitação, infiltração e escoamento superficial, mantido pela energia solar e pela gravidade",
        EVIDENCE,
        {},
        session_context=SESSION_CONTEXT,
        pending_review_action="answer",
        topic_context={"topic_name": "Ciclo Hidrológico"},
    )
    weak = deterministic_revisa_answer(
        "é só chuva",
        EVIDENCE,
        {},
        session_context=SESSION_CONTEXT,
        pending_review_action="answer",
        topic_context={"topic_name": "Ciclo Hidrológico"},
    )
    hint = deterministic_revisa_answer(
        "me dá uma dica",
        EVIDENCE,
        {},
        session_context=SESSION_CONTEXT,
        pending_review_action="hint",
        topic_context={"topic_name": "Ciclo Hidrológico"},
    )
    assert "O que ajustar:" in partial and "infiltração" in partial
    assert "Resposta esperada:" in partial and "energia solar" in partial and "gravidade" in partial
    assert EVIDENCE[0]["text"] not in partial
    assert "O que ajustar:" not in complete
    assert "Ainda não apareceu uma ideia correta" in weak
    assert hint.startswith("Dica:")
    assert "Pense nos termos centrais" not in hint
    assert SESSION_CONTEXT["pending_review"]["question"] not in hint
    assert "movimento contínuo da água" in hint
    assert "evaporação" in hint or "condensação" in hint
    assert "Fontes:" not in hint and "[S1]" not in hint
    print("revisa_smoke ok", counts)


if __name__ == "__main__":
    asyncio.run(main())
