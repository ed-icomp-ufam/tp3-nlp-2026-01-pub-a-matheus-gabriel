"""Versioned prompts and deterministic response templates."""

from __future__ import annotations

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
    if _review_question_mode(intent, pending_review_action):
        system = (
            "Você inicia uma revisão ativa para o aluno. Fale diretamente com ele. "
            "Gere uma pergunta de revisão clara, curta e respondível usando somente as evidências MCP. "
            "Não avalie a resposta do aluno, não liste lacunas e não diga que a resposta está incompleta, "
            "porque ele ainda não respondeu. Não escreva instruções sobre o aluno, como 'peça ao aluno'. "
            "Na seção Como responder:, não responda à pergunta; dê apenas orientação geral de formato. "
            "Não use Markdown. Use exatamente os títulos: Pergunta:, Como responder:, Fontes:. "
            "Toda resposta deve citar pelo menos [S1] e citar apenas fontes disponíveis."
        )
    else:
        system = (
            "Você avalia uma resposta de revisão do aluno. Fale diretamente com ele. "
            "Use 'sua resposta' ou 'você'; nunca fale do aluno em terceira pessoa. "
            "Compare a resposta atual com a pergunta pendente quando ela existir e com as evidências MCP. "
            "Aponte acertos antes das lacunas. Se a resposta estiver correta, diga que as lacunas centrais "
            "são pequenas ou ausentes. Se estiver incompleta, seja específico e breve. "
            "Não use Markdown. Use exatamente os títulos: Pergunta:, Avaliação:, "
            "Lacunas percebidas:, Recomendação de revisão:, Fontes:. "
            "Toda resposta deve citar pelo menos [S1] e citar apenas fontes disponíveis."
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
        f"Explicação:\nA evidência recuperada pelo MCP indica que este ponto deve ser entendido a partir do trecho citado. "
        f"{'Vou manter a explicação mais direta e gradual por causa do histórico do aluno. ' if simple else ''}"
        f"Use a fonte [{sid}] como base principal.\n\n"
        f"Exemplo:\nPense no conceito como uma relação entre os elementos descritos no corpus, sem extrapolar além da fonte [{sid}].\n\n"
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
    if not evidence:
        return SAFE_REFUSAL
    source_id = evidence[0]["source_id"]
    topic = (
        (topic_context or {}).get("topic_name")
        or (topic_context or {}).get("topic_id")
        or (evidence[0].get("topics") or ["tópico recuperado"])[0]
    )
    pending = (session_context or {}).get("pending_review") or {}
    if _review_question_mode(intent, pending_review_action):
        return (
            f"Pergunta:\nExplique, com suas palavras, o conceito de {topic} e mencione os elementos centrais apresentados na fonte [{source_id}].\n\n"
            "Como responder:\nResponda em 2 ou 3 frases. Tente definir o conceito primeiro e depois cite os processos, partes ou relações principais.\n\n"
            f"Fontes:\n{citation_lines(evidence[:2])}"
        )
    if pending_review_action == "answer":
        question = pending.get("question") or f"Explique, com suas palavras, o ponto central sobre {topic} apresentado na fonte [{source_id}]."
        evaluation = "Sua resposta foi comparada com a pergunta de revisão pendente e com o trecho recuperado."
    else:
        question = f"Explique, com suas palavras, o ponto central sobre {topic} apresentado na fonte [{source_id}]."
        evaluation = "Sua resposta foi comparada com o trecho recuperado. Lacunas aparecem se ela não menciona os elementos centrais da fonte."
    return (
        f"Pergunta:\n{question}\n\n"
        f"Avaliação:\n{evaluation}\n\n"
        f"Lacunas percebidas:\nVerifique se sua resposta menciona: {first_sentence(evidence[0].get('text', ''), 180)} [{source_id}]\n\n"
        f"Recomendação de revisão:\nRevise {topic} usando passos curtos e compare sua resposta com a fonte citada.\n\n"
        f"Fontes:\n{citation_lines(evidence[:1])}"
    )


def _review_question_mode(intent: str, pending_review_action: str) -> bool:
    return intent == "start_review" and pending_review_action in {"none", "new_request"}
