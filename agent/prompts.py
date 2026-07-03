"""Versioned prompts and deterministic response templates."""

from __future__ import annotations

import re
import unicodedata
from typing import Any

from agent.rag import SAFE_REFUSAL, citation_lines, first_sentence


def _evidence_block(evidence: list[dict[str, Any]]) -> str:
    if not evidence:
        return "Nenhuma evidência disponível."
    blocks = []
    for item in evidence:
        blocks.append(
            f"[{item['source_id']}]\n"
            f"chunk_id: {item.get('chunk_id')}\n"
            f"source_url: {item.get('source_url')}\n"
            f"topics: {item.get('topics')}\n"
            f"evaluator_score: {item.get('evaluator_score')}\n"
            f"text: {item.get('text')}"
        )
    return "\n\n".join(blocks)


def _memory_block(memory: dict[str, Any]) -> str:
    if not memory or not memory.get("memory_used"):
        return "Sem sinais pedagógicos persistidos para esta resposta."
    lines = []
    mastery_rows = memory.get("topic_mastery", [])
    if mastery_rows:
        lines.append(
            "Maestria por tópico: "
            + "; ".join(f"{row['topic']}: {row['mastery_level']}" for row in mastery_rows[:4])
            + "."
        )
    low_topics = [row["topic"] for row in mastery_rows if row.get("mastery_level") == "low"]
    if low_topics:
        lines.append("Tópicos com baixa familiaridade: " + ", ".join(low_topics[:4]) + ".")
    doubts = memory.get("frequent_doubts", [])
    if doubts:
        lines.append(
            "Dúvidas recorrentes: "
            + "; ".join(f"{row['topic']}: {row['doubt_summary']}" for row in doubts[:3])
            + "."
        )
    return "\n".join(lines) if lines else "Sem sinais pedagógicos persistidos para esta resposta."


def _session_block(session_context: dict[str, Any] | None) -> str:
    if not session_context:
        return "Sem contexto conversacional relevante."
    lines = []
    if session_context.get("last_topic"):
        lines.append(f"Último tópico trabalhado: {session_context['last_topic']}.")
    pending = session_context.get("pending_review")
    if pending:
        lines.append(
            "Revisão pendente: "
            f"tópico={pending.get('topic')}; pergunta={pending.get('question')}"
        )
    messages = session_context.get("recent_messages", [])
    if messages:
        compact = []
        for row in messages[-4:]:
            content = " ".join(str(row.get("content", "")).split())[:180]
            compact.append(f"{row.get('role')}: {content}")
        lines.append("Histórico recente: " + " | ".join(compact))
    return "\n".join(lines) if lines else "Sem contexto conversacional relevante."


def build_explain_prompt(
    *,
    user_input: str,
    evidence: list[dict[str, Any]],
    memory: dict[str, Any],
    session_context: dict[str, Any] | None = None,
    pending_review_action: str = "none",
) -> list[dict[str, str]]:
    review_note = (
        "Se a mensagem for esclarecimento de uma revisão pendente, responda à dúvida e mantenha a revisão aberta. "
        if pending_review_action == "clarification"
        else ""
    )
    return [
        {
            "role": "system",
            "content": (
                "Você é um tutor acadêmico. Use somente as evidências MCP fornecidas. "
                "Não invente conteúdo. Cite apenas IDs existentes no formato [S1]. "
                "Nunca mencione MCP, chunk, corpus ou ferramentas internas ao aluno. "
                "Se não houver suporte suficiente, responda com a recusa segura. "
                "Não use Markdown. Use exatamente estes títulos, nesta ordem: "
                "Resposta curta:, Explicação:, Exemplo:, Fontes:. "
                "Toda resposta de conteúdo deve citar pelo menos [S1]. "
                "Use o histórico apenas para resolver referências conversacionais; fatos devem vir das evidências MCP. "
                "Só mencione limite/incerteza quando a cobertura das evidências for parcial ou insuficiente. "
                + review_note
            ),
        },
        {
            "role": "user",
            "content": (
                f"Pergunta do aluno:\n{user_input}\n\n"
                f"Contexto da sessão:\n{_session_block(session_context)}\n\n"
                f"Memória pedagógica:\n{_memory_block(memory)}\n\n"
                f"Evidências MCP:\n{_evidence_block(evidence)}"
            ),
        },
    ]


def build_simulado_prompt(
    *,
    user_input: str,
    evidence: list[dict[str, Any]],
    memory: dict[str, Any],
    session_context: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "Responda em modo prova. Não dê dica antes da resposta. "
                "Use somente evidências MCP e cite apenas fontes disponíveis. "
                "Não use Markdown. Para objetiva, use exatamente: Alternativa:, "
                "Justificativa curta:, Fontes:. Para discursiva, use exatamente: "
                "Resposta:, Fontes:. Toda resposta deve citar pelo menos [S1]."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Questão do aluno:\n{user_input}\n\n"
                f"Contexto da sessão:\n{_session_block(session_context)}\n\n"
                f"Memória pedagógica:\n{_memory_block(memory)}\n\n"
                f"Evidências MCP:\n{_evidence_block(evidence)}"
            ),
        },
    ]


def build_revisa_prompt(
    *,
    user_input: str,
    evidence: list[dict[str, Any]],
    memory: dict[str, Any],
    session_context: dict[str, Any] | None = None,
    pending_review_action: str = "none",
    intent: str = "",
    topic_context: dict[str, Any] | None = None,
) -> list[dict[str, str]]:
    topic = (topic_context or {}).get("topic_name") or (topic_context or {}).get("topic_id") or "tópico recuperado"
    pending = (session_context or {}).get("pending_review") or {}
    if pending_review_action == "hint":
        system = (
            "Você dá uma dica curta para uma pergunta de revisão pendente. "
            "Fale diretamente com o aluno. Não responda à pergunta completa. "
            "Não cite fontes. Não mencione MCP, chunk, corpus ou ferramentas internas. "
            "Não use Markdown. Use exatamente o título: Dica:."
        )
    elif _review_question_mode(intent, pending_review_action):
        system = (
            "Você inicia uma revisão ativa para o aluno. Fale diretamente com ele. "
            "Gere uma pergunta de revisão clara, curta e respondível usando somente as evidências MCP. "
            "Não dê dica, não diga como responder, não cite fontes, não avalie e não liste lacunas. "
            "Não mencione MCP, chunk, corpus ou ferramentas internas. "
            "Não use Markdown. Use exatamente o título: Pergunta:."
        )
    else:
        system = (
            "Você avalia uma resposta de revisão do aluno. Fale diretamente com ele. "
            "Use 'sua resposta' ou 'você'; nunca fale do aluno em terceira pessoa. "
            "Compare a resposta atual com a pergunta pendente e com os critérios esperados. "
            "Não cobre conceitos que não estejam nos critérios esperados. "
            "Se o aluno disser que não sabe, não use este modo; isso deve ser explicação. "
            "Não mencione MCP, chunk, corpus ou ferramentas internas. "
            "Não use Markdown. Use os títulos: Avaliação:, Pontos corretos:, O que faltou:, "
            "Recomendação de revisão:, Material para revisar:. "
            "Use O que faltou: somente se houver algo central faltando."
        )
    return [
        {
            "role": "system",
            "content": system,
        },
        {
            "role": "user",
            "content": (
                f"Pedido/resposta do aluno:\n{user_input}\n\n"
                f"Tópico resolvido:\n{topic}\n\n"
                f"Critérios esperados:\n{_expected_points_block(pending)}\n\n"
                f"Contexto da sessão:\n{_session_block(session_context)}\n\n"
                f"Memória pedagógica:\n{_memory_block(memory)}\n\n"
                f"Evidências MCP:\n{_evidence_block(evidence)}"
            ),
        },
    ]


def deterministic_explain_answer(
    user_input: str,
    evidence: list[dict[str, Any]],
    memory: dict[str, Any],
    *,
    pending_review_action: str = "none",
) -> str:
    if not evidence:
        return SAFE_REFUSAL
    first = evidence[0]
    sid = first["source_id"]
    simple = memory.get("memory_used") and any(
        row.get("mastery_level") == "low" for row in memory.get("topic_mastery", [])
    )
    prefix = "Em passos curtos: " if simple else ""
    recommendation = ""
    if memory.get("frequent_doubts"):
        topic = memory["frequent_doubts"][0]["topic"]
        recommendation = f"\n\nRecomendação: revise novamente o tópico {topic}, pois ele aparece como dúvida recorrente."
    reminder = "\n\nQuando quiser, responda à pergunta de revisão anterior." if pending_review_action == "clarification" else ""
    return (
        f"Resposta curta:\n{prefix}{first_sentence(first.get('text', ''))} [{sid}]\n\n"
        f"Explicação:\nA fonte consultada indica que este ponto deve ser entendido a partir do trecho citado. "
        f"{'Vou manter a explicação mais direta e gradual por causa do histórico do aluno. ' if simple else ''}"
        f"Use a fonte [{sid}] como base principal.\n\n"
        f"Exemplo:\nPense no conceito como uma relação entre os elementos descritos na fonte [{sid}].\n\n"
        f"Fontes:\n{citation_lines(evidence)}{recommendation}{reminder}"
    )


def deterministic_simulado_answer(user_input: str, evidence: list[dict[str, Any]]) -> str:
    if not evidence:
        return SAFE_REFUSAL
    source_id = evidence[0]["source_id"]
    is_objective = any(marker in user_input.lower() for marker in ["alternativa", "a)", "b)", "c)", "d)", "e)"])
    if is_objective:
        return (
            f"Alternativa: A\n\n"
            f"Justificativa curta:\nA alternativa deve ser escolhida apenas se corresponder ao trecho: "
            f"{first_sentence(evidence[0].get('text', ''))} [{source_id}]\n\n"
            f"Fontes:\n{citation_lines(evidence[:1])}"
        )
    return (
        f"Resposta:\n{first_sentence(evidence[0].get('text', ''))} [{source_id}]\n\n"
        f"Fontes:\n{citation_lines(evidence[:1])}"
    )


def deterministic_revisa_answer(
    user_input: str,
    evidence: list[dict[str, Any]],
    memory: dict[str, Any],
    *,
    session_context: dict[str, Any] | None = None,
    pending_review_action: str = "none",
    intent: str = "",
    topic_context: dict[str, Any] | None = None,
) -> str:
    pending = (session_context or {}).get("pending_review") or {}
    if pending_review_action == "hint":
        question = pending.get("question") or "a pergunta de revisão"
        return f"Dica:\nPense nos termos centrais da pergunta: {question}"
    if not evidence:
        return SAFE_REFUSAL
    topic = (
        (topic_context or {}).get("topic_name")
        or (topic_context or {}).get("topic_id")
        or (evidence[0].get("topics") or ["tópico recuperado"])[0]
    )
    if _review_question_mode(intent, pending_review_action):
        return (
            f"Pergunta:\nExplique, com suas palavras, o conceito de {topic}."
        )
    if pending_review_action == "answer":
        evaluation = "Sua resposta foi comparada com a pergunta de revisão pendente e com os pontos esperados."
    else:
        evaluation = "Sua resposta foi comparada com os pontos esperados do tópico."
    expected = pending.get("expected_points") or _fallback_expected_points(evidence)
    covered, missing = _split_review_points(user_input, expected)
    correct_text = (
        "Você cobriu: " + "; ".join(covered[:5]) + "."
        if covered
        else "Sua resposta ainda não cobriu os pontos centrais da pergunta."
    )
    missing_section = ""
    if missing:
        missing_section = "\n\nO que faltou:\nRevise: " + "; ".join(missing[:5]) + "."
    recommendation = (
        f"Revise {topic} focando nesses pontos e tente responder novamente com suas palavras."
        if missing
        else f"Mantenha esse resumo e avance para uma pergunta mais difícil sobre {topic} quando quiser."
    )
    return (
        f"Avaliação:\n{evaluation}\n\n"
        f"Pontos corretos:\n{correct_text}{missing_section}\n\n"
        f"Recomendação de revisão:\n{recommendation}\n\n"
        f"Material para revisar:\n{citation_lines(evidence[:1])}"
    )


def _review_question_mode(intent: str, pending_review_action: str) -> bool:
    return intent == "start_review" and pending_review_action in {"none", "new_request"}


def _expected_points_block(pending: dict[str, Any]) -> str:
    points = pending.get("expected_points") or []
    return "; ".join(str(point) for point in points[:8]) if points else "Sem critérios salvos; use a evidência principal."


def _fallback_expected_points(evidence: list[dict[str, Any]]) -> list[str]:
    if not evidence:
        return []
    sentence = first_sentence(str(evidence[0].get("text", "")), 260)
    return [part.strip(" .") for part in sentence.split(",") if part.strip(" .")]


def _split_review_points(user_input: str, expected: list[str]) -> tuple[list[str], list[str]]:
    answer_terms = _content_terms(user_input)
    covered: list[str] = []
    missing: list[str] = []
    for point in expected:
        terms = _content_terms(point)
        if terms and len(answer_terms & terms) >= max(1, min(2, len(terms))):
            covered.append(point)
        else:
            missing.append(point)
    return covered, missing


def _content_terms(text: str) -> set[str]:
    normalized = unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()
    words = set(re.findall(r"[a-z0-9]{4,}", normalized))
    stop = {"resposta", "errada", "explique", "conceito", "sobre", "como", "com", "suas", "palavras", "envolvendo"}
    return words - stop
