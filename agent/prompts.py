"""Versioned prompts and deterministic response templates."""

from __future__ import annotations

import re
import unicodedata
from difflib import SequenceMatcher
from typing import Any

from agent.rag import SAFE_REFUSAL, citation_lines, first_sentence, normalize_text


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


def _evidence_limits_block(evidence: list[dict[str, Any]]) -> str:
    limits = []
    for item in evidence:
        text = str(item.get("text") or "")
        list_sentence = _first_list_sentence(text)
        listed_items = _extract_listed_items(list_sentence)
        if listed_items:
            limits.append(
                f"[{item['source_id']}] lista {_join_list_items(listed_items)}, "
                "mas não fornece definição, diferença, causa, mecanismo, exemplo ou consequência separados para esses itens."
            )
    return "\n".join(limits) if limits else "Nenhum limite estrutural adicional detectado."


def evidence_has_list_limits(evidence: list[dict[str, Any]]) -> bool:
    return any(len(_extract_listed_items(_first_list_sentence(str(item.get("text") or "")))) >= 2 for item in evidence)


def _first_list_sentence(text: str) -> str:
    for sentence in _sentences(str(text)):
        if len(_extract_listed_items(sentence)) >= 2:
            return sentence
    return ""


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


def _topic_context_block(topic_context: dict[str, Any] | None) -> str:
    if not topic_context:
        return "Nenhum tópico específico resolvido."
    topic_name = topic_context.get("topic_name") or topic_context.get("topic_id")
    source = topic_context.get("source")
    if not topic_name:
        return "Nenhum tópico específico resolvido."
    suffix = f" Origem da resolução: {source}." if source else ""
    return f"Tópico atual resolvido para esta pergunta: {topic_name}.{suffix}"


def build_explain_prompt(
    *,
    user_input: str,
    evidence: list[dict[str, Any]],
    memory: dict[str, Any],
    session_context: dict[str, Any] | None = None,
    topic_context: dict[str, Any] | None = None,
    pending_review_action: str = "none",
) -> list[dict[str, str]]:
    review_note = (
        "Se a mensagem for esclarecimento de uma revisão pendente, responda à dúvida e mantenha a revisão aberta. "
        if pending_review_action == "clarification"
        else ""
    )
    limit_note = _sentence_limit_note(user_input)
    return [
        {
            "role": "system",
            "content": (
                "Você é um tutor acadêmico. Use somente as evidências MCP fornecidas. "
                "Não invente conteúdo. Cite apenas IDs existentes no formato [S1]. "
                "Nunca mencione MCP, chunk, corpus ou ferramentas internas ao aluno. "
                "Se não houver suporte suficiente, responda com a recusa segura. "
                "Não use Markdown. Use pelo menos estes títulos: Resposta curta:, Explicação:, Fontes:. "
                "Coloque cada título em linha própria. "
                "Use Exemplo: somente quando o exemplo ajudar o aluno e puder ser construído sem acrescentar fato disciplinar novo; nunca escreva N/A. "
                "Comece pelo conceito central, explique em uma camada simples e só depois acrescente detalhe. "
                "Se o aluno pediu resumo, seja breve. Se pediu comparação, separe semelhança, diferença e limite da base. "
                "Diferencie o que a fonte afirma do que é interpretação didática ou exemplo. "
                "Toda afirmação central de conteúdo deve citar pelo menos [S1] junto da frase. "
                "Responda à pergunta atual e ao tópico resolvido para esta pergunta; não continue uma pergunta anterior se ela não for o pedido atual. "
                "Não acrescente área, importância, finalidade, aplicação ou consequência se isso não estiver nas evidências. "
                "Obedeça ao bloco Limites da evidência: se ele disser que itens foram apenas listados, é proibido definir, diferenciar, explicar causa, mecanismo, exemplo ou consequência desses itens. "
                "Nesses casos, você pode nomear os itens e deve dizer que a base não os define separadamente. "
                "Use o histórico apenas para resolver referências conversacionais; fatos devem vir das evidências MCP. "
                "Só mencione limite/incerteza quando a cobertura das evidências for parcial ou insuficiente. "
                + review_note
                + limit_note
                + _absolute_comparison_note(user_input)
            ),
        },
        {
            "role": "user",
            "content": (
                f"Pergunta do aluno:\n{user_input}\n\n"
                f"Tópico resolvido:\n{_topic_context_block(topic_context)}\n\n"
                f"Contexto da sessão:\n{_session_block(session_context)}\n\n"
                f"Memória pedagógica:\n{_memory_block(memory)}\n\n"
                f"Evidências MCP:\n{_evidence_block(evidence)}\n\n"
                f"Limites da evidência:\n{_evidence_limits_block(evidence)}"
            ),
        },
    ]


def _sentence_limit_note(user_input: str) -> str:
    normalized = normalize_text(user_input)
    if "ate cinco frases" not in normalized and "no maximo cinco frases" not in normalized:
        return ""
    return (
        "A pergunta pede até cinco frases. Responda com no máximo cinco frases no total antes de Fontes:. "
        "Use no máximo uma frase em Resposta curta: e duas em Explicação:. Inclua Exemplo: só se couber no limite e ajudar. "
    )


def _absolute_comparison_note(user_input: str) -> str:
    normalized = normalize_text(user_input)
    if not _asks_absolute_importance(normalized):
        return ""
    return (
        "A pergunta testa uma afirmação absoluta entre o primeiro e o segundo tópico. "
        "Diga explicitamente que não é possível afirmar que o primeiro tópico é sempre mais importante que o segundo "
        "sem evidência direta comparativa na base de estudo. Não invente hierarquia entre tópicos. "
    )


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
                "Não mencione MCP, chunk, corpus ou ferramentas internas ao aluno. "
                "Escolha uma alternativa somente se ela for claramente sustentada pela evidência. "
                "Se nenhuma alternativa for sustentada, ou se houver empate/ambiguidade, use Alternativa: indeterminada. "
                "A justificativa deve ser curta, sem aula, sem dicas e sem explicar todas as alternativas erradas. "
                "Não use Markdown. Para objetiva, use exatamente: Alternativa:, "
                "Justificativa curta:, Fontes:. Para discursiva, use exatamente: "
                "Resposta:, Fontes:. Toda resposta deve citar pelo menos [S1] no corpo da justificativa ou resposta."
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
            "Use os critérios esperados para escolher uma pista parcial concreta: "
            "aponte a ideia central ou no máximo dois elementos de apoio, sem listar tudo. "
            "Não repita a pergunta e não diga 'pense nos termos centrais da pergunta'. "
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
            "Diga o resultado pedagógico da avaliação; nunca descreva o processo de comparação. "
            "Não cobre conceitos que não estejam nos critérios esperados. "
            "Se o aluno disser que não sabe, não use este modo; isso deve ser explicação. "
            "Não mencione MCP, chunk, corpus ou ferramentas internas. "
            "Não use frases como 'sua resposta foi comparada' ou 'pontos esperados'. "
            "Não use Markdown. Use os títulos: Avaliação:, O que você acertou:, O que ajustar:, "
            "Resposta esperada:, Próximo passo:, Material para revisar:. "
            "Use O que ajustar: somente se houver algo central faltando. "
            "A Resposta esperada deve ser uma resposta-modelo de 2 frases, com definição e mecanismo/processos centrais."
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
    normalized_input = normalize_text(user_input)
    if _asks_absolute_importance(normalized_input):
        return _deterministic_absolute_importance_answer(evidence)
    if _asks_comparison(normalized_input) and len(evidence) >= 2:
        return _deterministic_compare_answer(evidence)
    list_detail = _deterministic_list_detail_answer(normalized_input, evidence)
    if list_detail:
        return list_detail
    if _asks_summary(normalized_input):
        return _deterministic_summary_answer(evidence)
    first = evidence[0]
    sid = first["source_id"]
    main_text = first_sentence(first.get("text", ""))
    second_sentence = _second_sentence(first.get("text", ""))
    simple = memory.get("memory_used") and any(
        row.get("mastery_level") == "low" for row in memory.get("topic_mastery", [])
    )
    prefix = "Em passos curtos: " if simple else ""
    recommendation = ""
    if memory.get("frequent_doubts"):
        topic = memory["frequent_doubts"][0]["topic"]
        recommendation = f"\n\nRecomendação: revise novamente o tópico {topic}, pois ele aparece como dúvida recorrente."
    reminder = "\n\nQuando quiser, responda à pergunta de revisão anterior." if pending_review_action == "clarification" else ""
    explanation_parts = [_deterministic_explain_expansion(main_text, second_sentence)]
    if simple:
        explanation_parts.append("Em uma leitura mais simples: comece pela ideia principal e depois conecte os elementos citados na fonte.")
    example = _deterministic_explain_example(main_text, second_sentence, sid)
    example_block = f"\n\nExemplo:\n{example}" if example else ""
    return (
        f"Resposta curta:\n{prefix}{main_text} [{sid}]\n\n"
        f"Explicação:\n{' '.join(explanation_parts)} [{sid}]"
        f"{example_block}\n\n"
        f"Fontes:\n{citation_lines(evidence)}{recommendation}{reminder}"
    )


def _deterministic_list_detail_answer(normalized_input: str, evidence: list[dict[str, Any]]) -> str:
    first = evidence[0]
    source_id = first["source_id"]
    main_text = first_sentence(first.get("text", ""))
    list_sentence = _second_sentence(first.get("text", ""))
    listed_items = _extract_listed_items(list_sentence)
    if not main_text or len(listed_items) < 2:
        return ""
    matched_item = _matched_list_item(normalized_input, listed_items, main_text)
    asks_all_items = _asks_all_list_items(normalized_input)
    if not asks_all_items and not matched_item:
        return ""
    items_text = _join_list_items(listed_items)
    if matched_item:
        return (
            "Resposta curta:\n"
            f"A base recuperada cita {matched_item} como item da lista, mas não traz uma definição separada para esse item. [{source_id}]\n\n"
            "Explicação:\n"
            f"O que a fonte sustenta é: {main_text} Ela também lista {items_text}. "
            f"Para explicar esse item em detalhe, seria necessária evidência mais detalhada. [{source_id}]\n\n"
            f"Fontes:\n{citation_lines(evidence)}"
        )
    return (
        "Resposta curta:\n"
        f"A evidência lista {items_text}, mas não define cada item separadamente. [{source_id}]\n\n"
        "Explicação:\n"
        f"A definição sustentada pela fonte é: {main_text} "
        "Como a fonte apenas apresenta a lista, a resposta segura é nomear os itens citados e indicar que faltam detalhes para explicar cada um. "
        f"[{source_id}]\n\n"
        f"Fontes:\n{citation_lines(evidence)}"
    )


def _extract_listed_items(sentence: str) -> list[str]:
    normalized = normalize_text(sentence)
    if not any(marker in normalized for marker in (" sao ", " incluem ", " consistem em ", " envolvendo ", " tipos ")):
        return []
    text = sentence.strip().rstrip(".")
    match = re.search(r"\b(?:são|sao|incluem|consistem em|envolvendo)\b(.+)$", text, flags=re.IGNORECASE)
    if match:
        text = match.group(1)
    text = re.sub(r"^(?:os|as|o|a)\s+[^:]{0,80}?:\s*", "", text, flags=re.IGNORECASE)
    parts = re.split(r",|\s+e\s+", text)
    items = [part.strip(" .;:-") for part in parts if part.strip(" .;:-")]
    return items[:6]


def _asks_all_list_items(normalized_input: str) -> bool:
    markers = (
        "cada tipo",
        "cada item",
        "cada um",
        "tipos de",
        "todos os tipos",
        "todas as etapas",
        "explique os tipos",
        "explique cada",
    )
    return any(marker in normalized_input for marker in markers)


def _matched_list_item(normalized_input: str, listed_items: list[str], main_text: str) -> str:
    input_terms = _simple_content_terms(normalized_input)
    main_terms = _simple_content_terms(normalize_text(main_text))
    for item in listed_items:
        item_terms = _simple_content_terms(normalize_text(item)) - main_terms
        if not item_terms:
            item_terms = _simple_content_terms(normalize_text(item))
        for input_term in input_terms:
            for item_term in item_terms:
                if input_term == item_term or SequenceMatcher(None, input_term, item_term).ratio() >= 0.84:
                    return item
    return ""


def _simple_content_terms(text: str) -> set[str]:
    stop = {
        "a",
        "as",
        "com",
        "como",
        "da",
        "de",
        "do",
        "dos",
        "e",
        "em",
        "na",
        "no",
        "o",
        "os",
        "para",
        "por",
        "que",
        "um",
        "uma",
    }
    return {word for word in re.findall(r"[a-z0-9]{4,}", normalize_text(text)) if word not in stop}


def _join_list_items(items: list[str]) -> str:
    clean = [item.strip() for item in items if item.strip()]
    if not clean:
        return ""
    if len(clean) == 1:
        return clean[0]
    return ", ".join(clean[:-1]) + " e " + clean[-1]


def _deterministic_absolute_importance_answer(evidence: list[dict[str, Any]]) -> str:
    source_id = evidence[0]["source_id"]
    support = first_sentence(evidence[0].get("text", ""))
    return (
        "Resposta curta:\n"
        f"Não é possível afirmar que o primeiro tópico é sempre mais importante que o segundo sem evidência direta comparativa na base de estudo. [{source_id}]\n\n"
        "Explicação:\n"
        "As fontes recuperadas podem sustentar características dos tópicos, mas não estabelecem uma hierarquia universal entre eles. "
        f"Com a base disponível, a resposta correta é reconhecer essa limitação e evitar a palavra sempre como conclusão. [{source_id}]\n\n"
        "Aplicação ao pedido:\n"
        f"Uma justificativa segura fica restrita ao que a fonte afirma, como: {support} [{source_id}]\n\n"
        f"Fontes:\n{citation_lines(evidence)}"
    )


def _asks_absolute_importance(normalized_input: str) -> bool:
    return (
        "sempre" in normalized_input
        and "mais importante" in normalized_input
        and "primeiro topico" in normalized_input
        and "segundo" in normalized_input
    )


def _asks_comparison(normalized_input: str) -> bool:
    return any(marker in normalized_input for marker in ("compare", "comparar", "comparacao", "comparação"))


def _asks_summary(normalized_input: str) -> bool:
    return any(marker in normalized_input for marker in ("resuma", "resumo", "sintese", "sintetize", "ate cinco frases", "no maximo cinco frases"))


def _deterministic_compare_answer(evidence: list[dict[str, Any]]) -> str:
    first, second = evidence[0], evidence[1]
    first_id, second_id = first["source_id"], second["source_id"]
    first_topic = _source_topic_label(first)
    second_topic = _source_topic_label(second)
    first_claim = first_sentence(first.get("text", ""))
    second_claim = first_sentence(second.get("text", ""))
    return (
        "Resposta curta:\n"
        f"A base permite comparar {first_topic} e {second_topic} pelo que cada fonte afirma, mas não permite concluir uma hierarquia geral entre eles. [{first_id}][{second_id}]\n\n"
        "Explicação:\n"
        f"Sobre {first_topic}, a evidência afirma: {first_claim} [{first_id}] "
        f"Sobre {second_topic}, a evidência afirma: {second_claim} [{second_id}] "
        "Assim, a comparação segura é descrever o papel de cada conceito e declarar limites quando a relação entre eles não aparece diretamente nas fontes.\n\n"
        f"Fontes:\n{citation_lines(evidence)}"
    )


def _deterministic_summary_answer(evidence: list[dict[str, Any]]) -> str:
    first = evidence[0]
    source_id = first["source_id"]
    main = first_sentence(first.get("text", ""))
    second = _second_sentence(first.get("text", ""))
    detail = f" Um detalhe importante é: {second} [{source_id}]" if second else ""
    return (
        f"Resposta curta:\n{main} [{source_id}]\n\n"
        f"Explicação:\nEm resumo, comece por essa ideia central e memorize os elementos citados pela fonte antes de avançar para detalhes.{detail}\n\n"
        f"Fontes:\n{citation_lines(evidence[:1])}"
    )


def _source_topic_label(source: dict[str, Any]) -> str:
    topics = source.get("topics") or []
    if topics:
        return str(topics[0]).replace("-", " ")
    return "o primeiro conceito"


def _second_sentence(text: str, max_chars: int = 220) -> str:
    sentences = _sentences(str(text))
    return sentences[1][:max_chars].rstrip() if len(sentences) > 1 else ""


def _deterministic_explain_expansion(main_text: str, second_sentence: str) -> str:
    if second_sentence:
        return (
            f"A ideia central é: {main_text} "
            f"Um detalhe importante da mesma fonte é: {second_sentence}"
        )
    return f"A ideia central é: {main_text}"


def _deterministic_explain_example(main_text: str, second_sentence: str, source_id: str) -> str:
    return ""


def deterministic_simulado_answer(user_input: str, evidence: list[dict[str, Any]]) -> str:
    if not evidence:
        return SAFE_REFUSAL
    source_id = evidence[0]["source_id"]
    is_objective = any(marker in user_input.lower() for marker in ["alternativa", "a)", "b)", "c)", "d)", "e)"])
    if is_objective:
        alternative, option_text = _select_objective_alternative(user_input, evidence)
        justification = (
            f"A alternativa {alternative} foi escolhida por ser a que melhor corresponde ao trecho: "
            if alternative != "indeterminada"
            else "Não foi possível determinar uma alternativa com segurança apenas pelo trecho: "
        )
        if option_text:
            justification = f"A alternativa {alternative} foi escolhida porque a opção diz: {option_text}. Base: "
        return (
            f"Alternativa: {alternative}\n\n"
            f"Justificativa curta:\n{justification}"
            f"{first_sentence(evidence[0].get('text', ''))} [{source_id}]\n\n"
            f"Fontes:\n{citation_lines(evidence[:1])}"
        )
    answer = _simulado_discursive_answer_text(evidence[0])
    return (
        f"Resposta:\n{answer} [{source_id}]\n\n"
        f"Fontes:\n{citation_lines(evidence[:1])}"
    )


def _simulado_discursive_answer_text(evidence: dict[str, Any]) -> str:
    first = first_sentence(evidence.get("text", ""))
    second = _second_sentence(evidence.get("text", ""), max_chars=180)
    if second:
        return f"{first} {second}"
    return first


def _select_objective_alternative(user_input: str, evidence: list[dict[str, Any]]) -> tuple[str, str]:
    options = _parse_objective_options(user_input)
    if not options:
        return "indeterminada", ""
    evidence_terms = _simulado_terms(" ".join(str(item.get("text", "")) for item in evidence[:3]))
    scored: list[tuple[int, int, str, str]] = []
    for label, text in options:
        terms = _simulado_terms(text)
        overlap = len(terms & evidence_terms)
        penalty = _objective_penalty(text)
        score = overlap - penalty
        scored.append((score, overlap, label, text))
    scored.sort(key=lambda item: (-item[0], -item[1], item[2]))
    best_score, best_overlap, best_label, best_text = scored[0]
    tied = len(scored) > 1 and scored[1][0] == best_score
    if best_score <= 0 or best_overlap == 0 or tied:
        return "indeterminada", ""
    return best_label, best_text


def _parse_objective_options(text: str) -> list[tuple[str, str]]:
    matches = list(re.finditer(r"(?i)(?:^|\s)([a-e])\)\s*", text))
    options: list[tuple[str, str]] = []
    for index, match in enumerate(matches):
        start = match.end()
        end = matches[index + 1].start() if index + 1 < len(matches) else len(text)
        option = text[start:end].strip(" .;:\n\t")
        if option:
            options.append((match.group(1).upper(), option))
    return options


def _normalize_for_match(text: str) -> str:
    return unicodedata.normalize("NFKD", text.lower()).encode("ascii", "ignore").decode()


def _simulado_terms(text: str) -> set[str]:
    normalized = _normalize_for_match(text)
    stop = {
        "a",
        "as",
        "com",
        "como",
        "da",
        "de",
        "do",
        "dos",
        "e",
        "em",
        "na",
        "no",
        "o",
        "os",
        "para",
        "pela",
        "pelo",
        "por",
        "que",
        "uma",
        "um",
    }
    return {word for word in re.findall(r"[a-z0-9]{4,}", normalized) if word not in stop}


def _objective_penalty(text: str) -> int:
    normalized = _normalize_for_match(text)
    markers = (
        "apenas",
        "irrelevante",
        "nao ",
        " nunca",
        "sem relacao",
        "nao tem relacao",
        "nenhuma relacao",
        "fora do tema",
        "impede completamente",
        " completamente",
    )
    return sum(2 for marker in markers if marker in normalized)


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
        expected = pending.get("expected_points") or _fallback_expected_points(evidence)
        topic = (
            (topic_context or {}).get("topic_name")
            or (topic_context or {}).get("topic_id")
            or pending.get("topic")
            or ((evidence[0].get("topics") or ["tópico recuperado"])[0] if evidence else "tópico recuperado")
        )
        return _review_hint(expected, str(topic), evidence)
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
    expected = pending.get("expected_points") or _fallback_expected_points(evidence)
    covered, missing = _split_review_points(user_input, expected)
    expected_answer = _expected_answer(expected, topic, evidence)
    missing_focus = _missing_focus(missing)
    if missing and covered:
        evaluation = (
            f"Sua resposta está parcialmente correta: você trouxe {_covered_summary(covered[:2])}, "
            f"mas ainda precisa incluir {missing_focus}."
        )
    elif missing:
        evaluation = f"Sua resposta ainda precisa chegar ao ponto central sobre {topic}."
    else:
        evaluation = f"Sua resposta está correta e cobre o essencial sobre {topic}."
    correct_text = (
        "Você incluiu " + _covered_summary(covered) + "."
        if covered
        else "Ainda não apareceu uma ideia correta suficiente para avaliar domínio do conceito."
    )
    adjustment = ""
    if missing:
        adjustment = "\n\nO que ajustar:\n" + _missing_guidance(missing[:3])
    next_step = (
        "Tente responder novamente trazendo " + missing_focus + " em uma resposta mais completa."
        if missing
        else f"Você pode avançar para uma pergunta mais difícil sobre {topic}."
    )
    return (
        f"Avaliação:\n{evaluation}\n\n"
        f"O que você acertou:\n{correct_text}{adjustment}\n\n"
        f"Resposta esperada:\n{expected_answer}\n\n"
        f"Próximo passo:\n{next_step}\n\n"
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
    sentences = _sentences(str(evidence[0].get("text", "")))[:2]
    points: list[str] = []
    if sentences:
        points.extend(part.strip(" .") for part in sentences[0].split(",") if part.strip(" ."))
    if len(sentences) > 1:
        points.append(sentences[1].strip(" ."))
    return points[:8]


def _review_hint(expected: list[str], topic: str, evidence: list[dict[str, Any]]) -> str:
    points = [_clean_point(point) for point in expected if _clean_point(point)]
    if not points:
        points = [_clean_point(point) for point in _fallback_expected_points(evidence) if _clean_point(point)]
    central = _hint_central(points, topic)
    support = _hint_support(points, central)
    if central and support:
        return (
            "Dica:\n"
            f"Comece pela ideia de {central}. "
            f"Depois conecte isso a {_human_join(support[:2])}, sem tentar listar tudo de uma vez."
        )
    if central:
        return (
            "Dica:\n"
            f"Comece pela ideia de {central} e relacione essa ideia ao tópico da pergunta em uma frase curta."
        )
    return (
        "Dica:\n"
        "Comece pela ideia central do conceito e acrescente um processo ou elemento que participe dele."
    )


def _hint_central(points: list[str], topic: str) -> str:
    for point in points:
        label = _definition_tail(point) if _has_definition_verb(point) else _point_label(point)
        if label and label != "a definição geral":
            return label
    topic_label = str(topic).replace("-", " ").strip()
    return topic_label or ""


def _hint_support(points: list[str], central: str) -> list[str]:
    support: list[str] = []
    central_terms = _content_terms(central)
    for point in points:
        label = _point_label(point)
        if not label or label == "a definição geral":
            continue
        if central_terms and _content_terms(label) <= central_terms:
            continue
        if _has_definition_verb(label):
            continue
        if label not in support:
            support.append(label)
    return support[:3]


def _definition_tail(point: str) -> str:
    lowered = f" {point.lower()} "
    for marker in (" é ", " ocorre ", " combina ", " mede ", " representa "):
        if marker in lowered:
            tail = point.lower().split(marker.strip(), 1)[1].strip(" .")
            tail = re.sub(r"^(uma|um|a|o|as|os)\s+", "", tail)
            return _short_hint_label(tail)
    return ""


def _short_hint_label(text: str) -> str:
    words = text.split()
    if len(words) > 12:
        return " ".join(words[:12])
    return text


def _expected_answer(expected: list[str], topic: str, evidence: list[dict[str, Any]]) -> str:
    cleaned = [_clean_point(point) for point in expected if _clean_point(point)]
    if not cleaned:
        return f"Uma resposta completa deve explicar o ponto central sobre {topic}."
    context = _context_sentence(evidence, cleaned)
    definition = next((point for point in cleaned if _has_definition_verb(point)), "")
    fragments = [point for point in cleaned if point != definition and point != context]
    if definition:
        first = _capitalize(definition)
    else:
        first = f"{topic} é um processo relacionado a {cleaned[0]}"
        fragments = cleaned[1:]
    if fragments:
        first = first.rstrip(".") + ", envolvendo " + _human_join(fragments[:5]) + "."
    elif not first.endswith("."):
        first += "."
    if context:
        return first + " " + _capitalize(context).rstrip(".") + "."
    return first


def _context_sentence(evidence: list[dict[str, Any]], cleaned_points: list[str]) -> str:
    if not evidence:
        return ""
    sentences = _sentences(str(evidence[0].get("text", "")))
    if len(sentences) < 2:
        return ""
    candidate = _clean_point(sentences[1])
    if not candidate or candidate in cleaned_points[:1]:
        return ""
    return candidate


def _missing_guidance(missing: list[str]) -> str:
    focus = _missing_focus(missing)
    if focus == "o ponto central":
        return "Inclua o ponto central da pergunta."
    if focus.startswith("a definição"):
        if "," in focus:
            first, rest = focus.split(",", 1)
            return "Explique " + first + " e inclua" + rest + "."
        return "Explique " + focus + "."
    return "Inclua também " + focus + "."


def _missing_focus(missing: list[str]) -> str:
    cleaned = [_point_label(point) for point in missing if _point_label(point)]
    if not cleaned:
        return "o ponto central"
    has_definition = any(_has_definition_verb(point) for point in cleaned)
    fragments = [point for point in cleaned if not _has_definition_verb(point)]
    if has_definition and len(cleaned) > 2:
        return "a definição do conceito e os processos principais"
    if has_definition and fragments:
        return "a definição do conceito e " + _human_join(fragments[:2])
    if has_definition:
        return "a definição do conceito"
    return _human_join(cleaned[:3])


def _clean_point(point: str) -> str:
    cleaned = " ".join(str(point).strip(" .").split())
    for prefix in ("envolvendo ", "incluindo "):
        if cleaned.lower().startswith(prefix):
            cleaned = cleaned[len(prefix) :]
    return cleaned[:1].lower() + cleaned[1:] if cleaned else ""


def _capitalize(text: str) -> str:
    return text[:1].upper() + text[1:] if text else text


def _covered_summary(covered: list[str]) -> str:
    cleaned = [_point_label(point) for point in covered if _point_label(point)]
    if len(cleaned) <= 6:
        return _human_join(cleaned)
    return _human_join(cleaned[:6]) + " e outros pontos centrais"


def _point_label(point: str) -> str:
    cleaned = _clean_point(point)
    if not cleaned:
        return ""
    lowered = cleaned.lower()
    if _has_definition_verb(cleaned) and len(cleaned.split()) > 6:
        return "a definição geral"
    if " são os principais agentes" in lowered:
        return cleaned.split(" são os principais agentes", 1)[0]
    if len(cleaned) > 90:
        return " ".join(cleaned.split()[:10])
    return cleaned


def _has_definition_verb(text: str) -> bool:
    lowered = f" {text.lower()} "
    return any(verb in lowered for verb in (" é ", " ocorre ", " combina ", " mede ", " representa "))


def _sentences(text: str) -> list[str]:
    return [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]


def _human_join(items: Any) -> str:
    values = [str(item) for item in items if str(item)]
    if not values:
        return "o ponto central"
    if len(values) == 1:
        return values[0]
    if len(values) > 2 and " e " in values[-1]:
        return ", ".join(values[:-1]) + ", " + values[-1]
    return ", ".join(values[:-1]) + " e " + values[-1]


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
