from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.intent import deterministic_intent


TOPICS = {
    "topics": [
        {"topic_id": "ciclo-hidrologico", "name": "Ciclo Hidrológico"},
        {"topic_id": "precipitacao", "name": "Precipitação"},
        {"topic_id": "bacias-hidrograficas", "name": "Bacias Hidrográficas"},
    ]
}


def assert_route(text: str, *, skill: str, intent: str, action: str = "none", pending: bool = False) -> None:
    context = {"pending_review": {"topic": "ciclo-hidrologico", "question": "Explique o ciclo."}} if pending else {}
    result = deterministic_intent(text, TOPICS, context)
    assert result["skill"] == skill, (text, result)
    assert result["intent"] == intent, (text, result)
    assert result["pending_review_action"] == action, (text, result)


def main() -> None:
    os.environ["TUTOR_USE_INTENT_LLM"] = "0"

    assert_route("eu gostaria de treinar esse assunto com 1 pergunta", skill="tutor-revisa", intent="start_review")
    assert_route("me faça uma pergunta sobre ciclo hidrológico", skill="tutor-revisa", intent="start_review")
    assert_route("quero praticar precipitação", skill="tutor-revisa", intent="start_review")
    assert_route("teste meu conhecimento sobre bacias", skill="tutor-revisa", intent="start_review")
    assert_route("quero testar meus conhecimentos sobre preciptação", skill="tutor-revisa", intent="start_review")
    assert_route("me ajude a testar meus conhecimentos sobre preciptação", skill="tutor-revisa", intent="start_review")

    assert_route("Modo ENADE: sobre ciclo hidrológico, a) envolve evaporação b) teoria musical", skill="tutor-simulado", intent="simulado")
    assert_route("responda esta questão: a) precipitação b) teoria musical", skill="tutor-simulado", intent="simulado")
    assert_route("questão discursiva: explique precipitação", skill="tutor-simulado", intent="simulado")

    assert_route("Explique ciclo hidrológico", skill="tutor-explica", intent="explain")
    assert_route("me dá uma dica", skill="tutor-revisa", intent="review_hint", action="hint", pending=True)
    assert_route("resposta: é o movimento da água", skill="tutor-revisa", intent="review_answer", action="answer", pending=True)
    assert_route("me dá uma dica", skill="tutor-explica", intent="explain")

    print("routing_intent_smoke ok")


if __name__ == "__main__":
    main()
