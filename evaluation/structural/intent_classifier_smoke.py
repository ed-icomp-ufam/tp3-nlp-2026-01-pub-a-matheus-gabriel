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


def main() -> None:
    os.environ["TUTOR_USE_INTENT_LLM"] = "0"
    pending = {"pending_review": {"topic": "ciclo-hidrologico", "question": "Explique o ciclo."}}
    assert deterministic_intent("Modo ENADE: a) evapora b) teoria musical", TOPICS, {})["skill"] == "tutor-simulado"
    assert deterministic_intent("Modo ENADE: a) evapora b) teoria musical", TOPICS, pending)["pending_review_action"] == "new_request"
    assert deterministic_intent("eu gostaria de treinar esse assunto com 1 pergunta", TOPICS, {})["skill"] == "tutor-revisa"
    assert deterministic_intent("me faça uma pergunta sobre ciclo hidrológico", TOPICS, {})["intent"] == "start_review"
    assert deterministic_intent("quero praticar precipitação", TOPICS, {})["skill"] == "tutor-revisa"
    assert deterministic_intent("quero testar meus conhecimentos sobre preciptação", TOPICS, {})["skill"] == "tutor-revisa"
    assert deterministic_intent("me ajude a testar meus conhecimentos sobre preciptação", TOPICS, {})["intent"] == "start_review"
    assert deterministic_intent("gostaria de revisar preciptação", TOPICS, {})["skill"] == "tutor-revisa"
    assert deterministic_intent("me relembra o que é hidrológico?", TOPICS, pending)["pending_review_action"] == "clarification"
    assert deterministic_intent("me dá uma dica", TOPICS, pending)["pending_review_action"] == "hint"
    assert deterministic_intent("não sei explicar", TOPICS, pending)["skill"] == "tutor-explica"
    assert deterministic_intent("é o movimento da água", TOPICS, pending)["pending_review_action"] == "answer"
    assert deterministic_intent("me avalie: não sei responder", TOPICS, pending)["skill"] == "tutor-explica"
    assert deterministic_intent("me avalie: não sei responder", TOPICS, {})["skill"] == "tutor-explica"
    assert deterministic_intent("cancela revisão", TOPICS, pending)["pending_review_action"] == "cancel"
    assert deterministic_intent("O que é precipitação?", TOPICS, pending)["pending_review_action"] == "new_request"
    print("intent_classifier_smoke ok")


if __name__ == "__main__":
    main()
