"""Intent classification for tutor turns."""

from __future__ import annotations

import json
import os
from typing import Any

from agent.rag import normalize_text, resolve_topic_context, tokenize


SKILLS = {"tutor-explica", "tutor-simulado", "tutor-revisa"}
INTENTS = {"explain", "simulado", "start_review", "review_answer", "review_clarification", "review_hint", "cancel_review"}
PENDING_ACTIONS = {"answer", "clarification", "hint", "new_request", "cancel", "none"}


async def classify_intent(user_input: str, topics: dict[str, Any], session_context: dict[str, Any]) -> dict[str, Any]:
    fallback = deterministic_intent(user_input, topics, session_context)
    normalized = normalize_text(user_input)
    hard_guardrail = _hard_routing_guardrail(user_input, topics, session_context)
    if hard_guardrail:
        return hard_guardrail
    if not _use_intent_llm():
        return fallback
    try:
        from agent.llm import build_chat_model

        llm = build_chat_model()
        result = await llm.ainvoke(_intent_prompt(user_input, topics, session_context))
        content = result.content if hasattr(result, "content") else str(result)
        parsed = _parse_json(content)
        sanitized = _sanitize(parsed, fallback, "llm")
        sanitized = _apply_routing_guardrails(sanitized, fallback, user_input, topics, session_context)
        explicit_pending_override = session_context.get("pending_review") and (
            fallback["skill"] == "tutor-simulado"
            or fallback["pending_review_action"] in {"cancel", "hint"}
        )
        if _looks_like_no_answer(normalized) or explicit_pending_override:
            fallback["intent_source"] = "deterministic"
            return fallback
        if not session_context.get("pending_review"):
            sanitized["pending_review_action"] = "none"
        else:
            _align_pending_action(sanitized)
            if fallback["pending_review_action"] == "new_request" and sanitized["pending_review_action"] == "clarification":
                sanitized.update(
                    {
                        "skill": fallback["skill"],
                        "intent": fallback["intent"],
                        "topic_hint": fallback["topic_hint"],
                        "normalized_query": fallback["normalized_query"],
                        "pending_review_action": "new_request",
                        "intent_source": "deterministic",
                    }
                )
        return sanitized
    except Exception:
        fallback["intent_source"] = "deterministic"
        return fallback


def deterministic_intent(user_input: str, topics: dict[str, Any], session_context: dict[str, Any]) -> dict[str, Any]:
    text = normalize_text(user_input)
    pending = session_context.get("pending_review")
    skill = "tutor-explica"
    intent = "explain"
    action = "none"

    if pending:
        hint = _topic_hint(user_input, topics)
        pending_topic = str(pending.get("topic") or "")
        if any(word in text for word in ("cancel", "cancela", "parar revisao", "deixa pra la", "desistir")):
            return _result("tutor-explica", "cancel_review", "cancel", topics, user_input, "deterministic")
        if _looks_like_simulado(text):
            return _result("tutor-simulado", "simulado", "new_request", topics, user_input, "deterministic")
        if _looks_like_hint_request(text):
            return _result("tutor-revisa", "review_hint", "hint", topics, user_input, "deterministic")
        if _looks_like_no_answer(text):
            return _result("tutor-explica", "review_clarification", "clarification", topics, user_input, "deterministic")
        if _looks_like_review_answer_request(text):
            return _result("tutor-revisa", "review_answer", "answer", topics, user_input, "deterministic")
        if _looks_like_review_request(text) and not _looks_like_clarification(text):
            return _result("tutor-revisa", "start_review", "new_request", topics, user_input, "deterministic")
        if hint and pending_topic and normalize_text(hint) != normalize_text(pending_topic):
            return _result("tutor-explica", "explain", "new_request", topics, user_input, "deterministic")
        if _looks_like_clarification(text):
            return _result("tutor-explica", "review_clarification", "clarification", topics, user_input, "deterministic")
        if _looks_like_question(text):
            return _result("tutor-explica", "explain", "new_request", topics, user_input, "deterministic")
        return _result("tutor-revisa", "review_answer", "answer", topics, user_input, "deterministic")

    if _looks_like_practice_request(text):
        skill, intent = "tutor-revisa", "start_review"
    elif _looks_like_simulado(text):
        skill, intent = "tutor-simulado", "simulado"
    elif _looks_like_no_answer(text):
        skill, intent = "tutor-explica", "explain"
    elif _looks_like_review_answer_request(text):
        skill, intent = "tutor-revisa", "start_review"
    elif _looks_like_review_request(text):
        skill, intent = "tutor-revisa", "start_review"
    return _result(skill, intent, action, topics, user_input, "deterministic")


def _result(
    skill: str,
    intent: str,
    action: str,
    topics: dict[str, Any],
    user_input: str,
    source: str,
) -> dict[str, Any]:
    return {
        "skill": skill,
        "intent": intent,
        "topic_hint": _topic_hint(user_input, topics),
        "normalized_query": normalize_text(user_input),
        "confidence": 0.75,
        "pending_review_action": action,
        "intent_source": source,
    }


def _use_intent_llm() -> bool:
    flag = os.getenv("TUTOR_USE_INTENT_LLM")
    if flag is not None:
        return flag.strip().lower() not in {"0", "false", "no", "off"}
    tutor_flag = os.getenv("TUTOR_USE_LLM")
    if tutor_flag is not None:
        return tutor_flag.strip().lower() not in {"0", "false", "no", "off"}
    return True


def _intent_prompt(user_input: str, topics: dict[str, Any], session_context: dict[str, Any]) -> list[dict[str, str]]:
    topic_rows = topics.get("topics", [])
    prompt_context = {
        "topics": [
            {"topic_id": row.get("topic_id"), "name": row.get("name")}
            for row in topic_rows
            if isinstance(row, dict)
        ],
        "last_topic": session_context.get("last_topic"),
        "pending_review": session_context.get("pending_review"),
        "recent_messages": session_context.get("recent_messages", [])[-4:],
    }
    return [
        {
            "role": "system",
            "content": (
                "Classifique a intenção de um aluno para um tutor acadêmico. "
                "Responda somente JSON válido, sem Markdown. Campos obrigatórios: "
                "skill, intent, topic_hint, normalized_query, confidence, pending_review_action. "
                "skill deve ser tutor-explica, tutor-simulado ou tutor-revisa. "
                "pending_review_action deve ser answer, clarification, hint, new_request, cancel ou none. "
                "Se houver revisão pendente, não assuma que a próxima mensagem é resposta: "
                "perguntas de ajuda são clarification, pedido de dica é hint, mudança de assunto é new_request. "
                "Questões de simulado, ENADE ou alternativas a)/b) são simulado com pending_review_action=new_request. "
                "Classifique como simulado somente quando o aluno trouxer uma questão para o tutor responder. "
                "Pedidos para treinar, praticar, fazer uma pergunta, gerar 1 pergunta ou testar conhecimento são start_review/tutor-revisa, não simulado. "
                "Se o aluno disser que não sabe responder, classifique como ajuda/explicação, não avaliação."
            ),
        },
        {
            "role": "user",
            "content": json.dumps(
                {"input": user_input, "context": prompt_context},
                ensure_ascii=False,
            ),
        },
    ]


def _parse_json(content: str) -> dict[str, Any]:
    text = content.strip()
    if not text.startswith("{"):
        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1 and end > start:
            text = text[start : end + 1]
    data = json.loads(text)
    return data if isinstance(data, dict) else {}


def _sanitize(data: dict[str, Any], fallback: dict[str, Any], source: str) -> dict[str, Any]:
    merged = dict(fallback)
    merged.update({key: data.get(key, merged.get(key)) for key in merged})
    if merged.get("skill") not in SKILLS:
        merged["skill"] = fallback["skill"]
    if merged.get("intent") not in INTENTS:
        merged["intent"] = fallback["intent"]
    if merged["intent"] in {"start_review", "review_answer", "review_hint"}:
        merged["skill"] = "tutor-revisa"
    elif merged["intent"] == "review_clarification":
        merged["skill"] = "tutor-explica"
    elif merged["intent"] == "simulado":
        merged["skill"] = "tutor-simulado"
    if merged.get("pending_review_action") not in PENDING_ACTIONS:
        merged["pending_review_action"] = fallback["pending_review_action"]
    if fallback.get("topic_hint") and merged.get("topic_hint") != fallback.get("topic_hint"):
        merged["topic_hint"] = fallback["topic_hint"]
    try:
        merged["confidence"] = float(merged.get("confidence", fallback["confidence"]))
    except (TypeError, ValueError):
        merged["confidence"] = fallback["confidence"]
    merged["intent_source"] = source
    return merged


def _align_pending_action(result: dict[str, Any]) -> None:
    intent = result.get("intent")
    if intent == "review_answer":
        result["pending_review_action"] = "answer"
    elif intent == "start_review":
        result["pending_review_action"] = "new_request"
    elif intent == "review_clarification":
        result["pending_review_action"] = "clarification"
    elif intent == "review_hint":
        result["pending_review_action"] = "hint"
    elif intent == "cancel_review":
        result["pending_review_action"] = "cancel"


def _hard_routing_guardrail(user_input: str, topics: dict[str, Any], session_context: dict[str, Any]) -> dict[str, Any] | None:
    text = normalize_text(user_input)
    pending = session_context.get("pending_review")
    if pending:
        if _looks_like_hint_request(text):
            return _result("tutor-revisa", "review_hint", "hint", topics, user_input, "deterministic")
        if _looks_like_no_answer(text):
            return _result("tutor-explica", "review_clarification", "clarification", topics, user_input, "deterministic")
    if _looks_like_practice_request(text) and not _looks_like_exam_answer_request(text):
        action = "new_request" if pending else "none"
        return _result("tutor-revisa", "start_review", action, topics, user_input, "deterministic")
    return None


def _apply_routing_guardrails(
    result: dict[str, Any],
    fallback: dict[str, Any],
    user_input: str,
    topics: dict[str, Any],
    session_context: dict[str, Any],
) -> dict[str, Any]:
    text = normalize_text(user_input)
    guarded = dict(result)
    pending = session_context.get("pending_review")
    if _looks_like_practice_request(text) and not _looks_like_exam_answer_request(text):
        return _result(
            "tutor-revisa",
            "start_review",
            "new_request" if pending else "none",
            topics,
            user_input,
            "deterministic",
        )
    if guarded.get("skill") == "tutor-simulado" and not _looks_like_exam_answer_request(text):
        if fallback.get("skill") == "tutor-revisa":
            fallback = dict(fallback)
            fallback["intent_source"] = "deterministic"
            return fallback
        guarded.update(
            _result("tutor-explica", "explain", "new_request" if pending else "none", topics, user_input, "deterministic")
        )
    if guarded.get("intent") == "review_answer" and not pending:
        guarded.update(_result("tutor-explica", "explain", "none", topics, user_input, "deterministic"))
    if guarded.get("intent") == "review_hint" and not pending:
        guarded.update(_result("tutor-explica", "explain", "none", topics, user_input, "deterministic"))
    return guarded


def _looks_like_simulado(text: str) -> bool:
    return _looks_like_exam_answer_request(text)


def _looks_like_exam_answer_request(text: str) -> bool:
    has_exam_marker = any(marker in text for marker in ("modo enade", "simulado", "questao discursiva", "questao objetiva"))
    has_answer_marker = any(marker in text for marker in ("responda", "responder", "alternativa", "escolha", "assinale"))
    has_options = "a)" in text and "b)" in text
    return has_options or (has_exam_marker and (has_answer_marker or "questao" in text))


def _looks_like_practice_request(text: str) -> bool:
    practice_markers = ("trein", "pratic", "exercit", "teste meu conhecimento", "me teste", "me testa")
    question_generation_markers = (
        "me faca uma pergunta",
        "me faça uma pergunta",
        "faca uma pergunta",
        "faça uma pergunta",
        "faca perguntas",
        "faça perguntas",
        "1 pergunta",
        "uma pergunta",
        "pergunte",
    )
    if any(marker in text for marker in question_generation_markers):
        return True
    return any(marker in text for marker in practice_markers) and not _looks_like_exam_answer_request(text)


def _looks_like_review_request(text: str) -> bool:
    return _looks_like_practice_request(text) or any(marker in text for marker in ("revis", "avalie", "corrig", "teste", "pergunt"))


def _looks_like_review_answer_request(text: str) -> bool:
    return any(marker in text for marker in ("me avalie", "avalie minha", "corrija", "corrige"))


def _looks_like_hint_request(text: str) -> bool:
    return any(marker in text for marker in ("dica", "pista", "me ajuda sem responder", "sem responder"))


def _looks_like_no_answer(text: str) -> bool:
    return any(marker in text for marker in ("nao sei", "não sei", "nao consigo", "não consigo", "nao lembro", "não lembro"))


def _looks_like_clarification(text: str) -> bool:
    return any(marker in text for marker in ("relembra", "explique", "o que e", "como funciona", "me ajuda", "nao entendi"))


def _looks_like_question(text: str) -> bool:
    return text.endswith("?") or any(marker in text for marker in ("o que", "como", "qual", "porque", "por que"))


def _topic_hint(user_input: str, topics: dict[str, Any]) -> str:
    context = resolve_topic_context(user_input, topics)
    return str(context.get("topic_id") or "")
