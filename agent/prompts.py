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


def build_explain_prompt(
    *,
    user_input: str,
    evidence: list[dict[str, Any]],
    memory: dict[str, Any],
) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "Você é um tutor acadêmico. Use somente as evidências MCP fornecidas. "
                "Não invente conteúdo. Cite apenas IDs existentes no formato [S1]. "
                "Se não houver suporte suficiente, responda com a recusa segura. "
                "Não use Markdown. Use exatamente estes títulos, nesta ordem: "
                "Resposta curta:, Explicação:, Exemplo:, Fontes:, Limite da resposta:. "
                "Toda resposta de conteúdo deve citar pelo menos [S1]."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Pergunta do aluno:\n{user_input}\n\n"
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
) -> list[dict[str, str]]:
    return [
        {
            "role": "system",
            "content": (
                "Você conduz revisão ativa. Gere pergunta, avaliação, lacunas, recomendação "
                "e fontes. Use apenas evidências MCP e adapte a recomendação à memória. "
                "Não use Markdown. Use exatamente os títulos: Pergunta:, Avaliação:, "
                "Lacunas percebidas:, Recomendação de revisão:, Fontes:. "
                "Se o aluno só pediu revisão, diga em Avaliação que ainda não avaliou "
                "uma resposta dele. Toda resposta deve citar pelo menos [S1]."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Pedido/resposta do aluno:\n{user_input}\n\n"
                f"Memória pedagógica:\n{_memory_block(memory)}\n\n"
                f"Evidências MCP:\n{_evidence_block(evidence)}"
            ),
        },
    ]


def deterministic_explain_answer(user_input: str, evidence: list[dict[str, Any]], memory: dict[str, Any]) -> str:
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
    return (
        f"Resposta curta:\n{prefix}{first_sentence(first.get('text', ''))} [{sid}]\n\n"
        f"Explicação:\nA evidência recuperada pelo MCP indica que este ponto deve ser entendido a partir do trecho citado. "
        f"{'Vou manter a explicação mais direta e gradual por causa do histórico do aluno. ' if simple else ''}"
        f"Use a fonte [{sid}] como base principal.\n\n"
        f"Exemplo:\nPense no conceito como uma relação entre os elementos descritos no corpus, sem extrapolar além da fonte [{sid}].\n\n"
        f"Fontes:\n{citation_lines(evidence)}\n\n"
        f"Limite da resposta:\nA resposta foi limitada às evidências retornadas pelo MCP.{recommendation}"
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


def deterministic_revisa_answer(user_input: str, evidence: list[dict[str, Any]], memory: dict[str, Any]) -> str:
    if not evidence:
        return SAFE_REFUSAL
    source_id = evidence[0]["source_id"]
    topic = (evidence[0].get("topics") or ["tópico recuperado"])[0]
    asked_for_question = any(trigger in user_input.lower() for trigger in ["quero revisar", "faça perguntas", "teste meu conhecimento", "vamos revisar"])
    evaluation = (
        "Ainda não avaliei uma resposta sua; responda à pergunta para eu apontar acertos e lacunas."
        if asked_for_question
        else "Sua resposta foi comparada com o trecho recuperado. Lacunas aparecem se ela não menciona os elementos centrais da fonte."
    )
    return (
        f"Pergunta:\nExplique, com suas palavras, o ponto central sobre {topic} apresentado na fonte [{source_id}].\n\n"
        f"Avaliação:\n{evaluation}\n\n"
        f"Lacunas percebidas:\nVerifique se sua resposta menciona: {first_sentence(evidence[0].get('text', ''), 180)} [{source_id}]\n\n"
        f"Recomendação de revisão:\nRevise {topic} usando passos curtos e compare sua resposta com a fonte citada.\n\n"
        f"Fontes:\n{citation_lines(evidence[:1])}"
    )
