"""LangGraph orchestration for the academic tutor."""

from __future__ import annotations

import os
import time
from typing import Any

from langgraph.graph import END, StateGraph

from agent.llm import DEFAULT_TEMPERATURE, build_chat_model, get_llm_config
from agent.logging_utils import append_jsonl, execution_record
from agent.mcp_client import ContentMCPClient, MCPContractError
from agent.memory import MemoryStore
from agent.prompts import (
    deterministic_explain_answer,
    deterministic_revisa_answer,
    deterministic_simulado_answer,
    build_explain_prompt,
    build_revisa_prompt,
    build_simulado_prompt,
)
from agent.rag import (
    SAFE_REFUSAL,
    SEED,
    assign_source_ids,
    citation_lines,
    dedupe_chunks,
    evidence_sufficient,
    plan_queries,
    rerank_evidence as rerank_chunks,
    strip_invalid_citations,
    validate_citation_ids,
)
from agent.state import TutorState


EXPLAIN_TRIGGERS = ("explique", "o que é", "não entendi", "me ensine", "aprofundar")
SIMULADO_TRIGGERS = ("responda como prova", "modo enade", "simulado", "questão discursiva")
REVISA_TRIGGERS = ("me avalie", "quero revisar", "faça perguntas", "teste meu conhecimento", "vamos revisar")


def build_graph(
    *,
    client: ContentMCPClient | None = None,
    memory_store: MemoryStore | None = None,
):
    mcp_client = client or ContentMCPClient()
    memory = memory_store or MemoryStore()

    async def route_skill(state: TutorState) -> dict[str, Any]:
        text = state.get("user_input", "").lower()
        skill = "tutor-explica"
        if any(trigger in text for trigger in REVISA_TRIGGERS):
            skill = "tutor-revisa"
        elif any(trigger in text for trigger in SIMULADO_TRIGGERS) or _looks_like_objective_question(text):
            skill = "tutor-simulado"
        elif any(trigger in text for trigger in EXPLAIN_TRIGGERS):
            skill = "tutor-explica"
        return {"skill": skill, "seed": SEED, "started_at": str(time.perf_counter())}

    async def load_memory(state: TutorState) -> dict[str, Any]:
        context = memory.get_prompt_context(
            state["user_id"],
            discipline=state.get("discipline"),
        )
        signals = _memory_signals(context)
        return {"memory": context, "memory_signals_used": signals}

    async def discover_topics(state: TutorState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        try:
            data = await mcp_client.list_topics()
        except (MCPContractError, Exception) as exc:
            errors.append(f"list_topics falhou: {exc}")
            return {"errors": errors, "topics": {}, "active_server": getattr(mcp_client, "active_server", None)}
        return {
            "topics": data,
            "discipline": data.get("discipline"),
            "corpus_hash": data.get("corpus_hash"),
            "active_server": mcp_client.active_server,
            "errors": errors,
        }

    async def plan_query(state: TutorState) -> dict[str, Any]:
        if _is_greeting(state.get("user_input", "")) or _asks_scope(state.get("user_input", "")) or _asks_sources(state.get("user_input", "")):
            return {"queries": []}
        return {"queries": plan_queries(state.get("user_input", ""), state.get("topics", {}))}

    async def retrieve_evidence(state: TutorState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        chunks: list[dict[str, Any]] = []
        corpus_hash = state.get("corpus_hash")
        for query in state.get("queries", [])[:3]:
            try:
                data = await mcp_client.corpus_query(query, k=5, filters=None)
                corpus_hash = corpus_hash or data.get("corpus_hash")
                chunks.extend(data.get("chunks", []))
            except (MCPContractError, Exception) as exc:
                errors.append(f"corpus_query falhou para '{query}': {exc}")
        return {"chunks": dedupe_chunks(chunks), "corpus_hash": corpus_hash, "errors": errors}

    async def rerank_evidence(state: TutorState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        selected = rerank_chunks(state.get("user_input", ""), state.get("chunks", []), state.get("topics", {}), limit=3)
        if not evidence_sufficient(selected):
            selected = []
        verified = []
        for chunk in selected:
            try:
                data = await mcp_client.get_chunk(str(chunk.get("chunk_id", "")))
                full = dict(chunk)
                full.update(data.get("chunk", data))
                full["score_final"] = chunk.get("score_final")
                full["lexical_overlap"] = chunk.get("lexical_overlap")
                verified.append(full)
            except (MCPContractError, Exception) as exc:
                errors.append(f"get_chunk falhou para '{chunk.get('chunk_id')}': {exc}")
                verified.append(chunk)
        return {"selected_evidence": verified, "errors": errors}

    async def build_prompt(state: TutorState) -> dict[str, Any]:
        citations = assign_source_ids(state.get("selected_evidence", []))
        memory_context = state.get("memory", {})
        if state.get("skill") == "tutor-simulado":
            prompt = build_simulado_prompt(user_input=state["user_input"], evidence=citations, memory=memory_context)
        elif state.get("skill") == "tutor-revisa":
            prompt = build_revisa_prompt(user_input=state["user_input"], evidence=citations, memory=memory_context)
        else:
            prompt = build_explain_prompt(user_input=state["user_input"], evidence=citations, memory=memory_context)
        return {"citations": citations, "selected_evidence": citations, "prompt": prompt}

    async def generate_answer(state: TutorState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        model = get_llm_config()
        if _is_greeting(state.get("user_input", "")):
            return {
                "answer": _greeting_answer(state),
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if _asks_scope(state.get("user_input", "")):
            return {
                "answer": _scope_answer(state),
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if _asks_sources(state.get("user_input", "")):
            return {
                "answer": _sources_answer(memory.get_last_answer_sources(state["user_id"])),
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if not state.get("selected_evidence"):
            return {
                "answer": SAFE_REFUSAL,
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors + ["evidência insuficiente"],
            }
        if _use_llm():
            try:
                llm = build_chat_model()
                result = await llm.ainvoke(state.get("prompt", []))
                return {
                    "answer": result.content if hasattr(result, "content") else str(result),
                    "model": model,
                    "temperature": DEFAULT_TEMPERATURE,
                    "errors": errors,
                }
            except Exception as exc:
                errors.append(f"LLM indisponível; resposta determinística usada: {exc}")
        answer = _deterministic_answer(state)
        return {"answer": answer, "model": model, "temperature": DEFAULT_TEMPERATURE, "errors": errors}

    async def validate_citations(state: TutorState) -> dict[str, Any]:
        answer = state.get("answer", "")
        citations = state.get("citations", [])
        if _is_greeting(state.get("user_input", "")) or _asks_scope(state.get("user_input", "")) or _asks_sources(state.get("user_input", "")):
            return {}
        if answer == SAFE_REFUSAL:
            return {}
        errors = list(state.get("errors", []))
        repaired = _repair_llm_answer(answer, state.get("skill", ""), citations, state.get("user_input", ""))
        if repaired != answer:
            answer = repaired
            errors.append("LLM normalizado para o formato obrigatório")
        if answer.strip().lower().startswith("recusa segura") and citations:
            return _deterministic_fallback(state, errors, "LLM recusou apesar de haver evidência selecionada")
        result = validate_citation_ids(answer, citations)
        if result["invalid"]:
            answer = strip_invalid_citations(answer, citations)
            errors.append(f"citações inválidas removidas: {result['invalid']}")
            result = validate_citation_ids(answer, citations)
        if not result["used"] and citations:
            answer = _append_sources(answer, citations)
            errors.append("fontes MCP anexadas à resposta do LLM")
            result = validate_citation_ids(answer, citations)
        if not _answer_has_required_shape(state.get("skill", ""), answer):
            return _deterministic_fallback(state, errors, "LLM não seguiu o formato obrigatório")
        if result["valid"]:
            if answer == state.get("answer", "") and errors == state.get("errors", []):
                return {}
            return {"answer": answer, "errors": errors}
        return _deterministic_fallback(state, errors, "LLM manteve citações inválidas após correção")

    async def update_memory(state: TutorState) -> dict[str, Any]:
        session_id = state.get("session_id") or memory.start_session(
            state["user_id"],
            active_server=state.get("active_server"),
            discipline=state.get("discipline"),
            corpus_hash=state.get("corpus_hash"),
        )
        memory.update_session_context(
            session_id,
            active_server=state.get("active_server"),
            discipline=state.get("discipline"),
            corpus_hash=state.get("corpus_hash"),
        )
        memory.save_message(session_id, role="user", content=state["user_input"], skill=state.get("skill"))
        answer_message_id = memory.save_message(
            session_id,
            role="assistant",
            content=state.get("answer", ""),
            skill=state.get("skill"),
            metadata={"errors": state.get("errors", [])},
        )
        if state.get("citations"):
            memory.save_answer_sources(answer_message_id, state.get("citations", []))
        _update_learning_memory(memory, state)
        return {"session_id": session_id}

    async def write_logs(state: TutorState) -> dict[str, Any]:
        started = float(state.get("started_at") or time.perf_counter())
        latency_ms = int((time.perf_counter() - started) * 1000)
        tool_calls = list(getattr(mcp_client, "tool_calls", []))
        full_state = dict(state)
        full_state.update({"latency_ms": latency_ms, "tool_calls": tool_calls})
        append_jsonl(execution_record(full_state))
        return {"latency_ms": latency_ms, "tool_calls": tool_calls}

    graph = StateGraph(TutorState)
    graph.add_node("route_skill", route_skill)
    graph.add_node("load_memory", load_memory)
    graph.add_node("discover_topics", discover_topics)
    graph.add_node("plan_query", plan_query)
    graph.add_node("retrieve_evidence", retrieve_evidence)
    graph.add_node("rerank_evidence", rerank_evidence)
    graph.add_node("build_prompt", build_prompt)
    graph.add_node("generate_answer", generate_answer)
    graph.add_node("validate_citations", validate_citations)
    graph.add_node("update_memory", update_memory)
    graph.add_node("write_logs", write_logs)
    graph.set_entry_point("route_skill")
    graph.add_edge("route_skill", "load_memory")
    graph.add_edge("load_memory", "discover_topics")
    graph.add_edge("discover_topics", "plan_query")
    graph.add_edge("plan_query", "retrieve_evidence")
    graph.add_edge("retrieve_evidence", "rerank_evidence")
    graph.add_edge("rerank_evidence", "build_prompt")
    graph.add_edge("build_prompt", "generate_answer")
    graph.add_edge("generate_answer", "validate_citations")
    graph.add_edge("validate_citations", "update_memory")
    graph.add_edge("update_memory", "write_logs")
    graph.add_edge("write_logs", END)
    return graph.compile()


def _looks_like_objective_question(text: str) -> bool:
    return all(marker in text for marker in ("a)", "b)")) or "alternativa" in text


def _clean_text(text: str) -> str:
    return " ".join(text.strip().lower().strip("!?.,;:").split())


def _is_greeting(text: str) -> bool:
    return _clean_text(text) in {"oi", "olá", "ola", "bom dia", "boa tarde", "boa noite", "hello", "hi"}


def _asks_scope(text: str) -> bool:
    clean = _clean_text(text)
    return any(word in clean for word in ("tópicos", "topicos", "assuntos", "conteúdos", "conteudos")) and any(
        word in clean for word in ("quais", "qual", "cobre", "conhece", "sabe", "posso")
    )


def _asks_sources(text: str) -> bool:
    clean = _clean_text(text)
    return "fontes" in clean and any(word in clean for word in ("anterior", "última", "ultima", "usadas"))


def _topic_names(state: TutorState) -> list[str]:
    topics = state.get("topics", {}).get("topics", [])
    return [str(topic.get("name") or topic.get("topic_id")) for topic in topics if isinstance(topic, dict)]


def _greeting_answer(state: TutorState) -> str:
    discipline = state.get("discipline") or "a disciplina conectada"
    topics = ", ".join(_topic_names(state)[:3])
    suffix = f" Tópicos disponíveis: {topics}." if topics else ""
    return f"Oi! Posso ajudar com {discipline}.{suffix} Envie uma dúvida, simulado ou pedido de revisão."


def _scope_answer(state: TutorState) -> str:
    discipline = state.get("discipline") or "a disciplina conectada"
    topics = _topic_names(state)
    if not topics:
        return f"O servidor MCP conectado informa a disciplina {discipline}, mas não retornou tópicos listáveis."
    return "Posso ajudar com " + discipline + ". Tópicos disponíveis: " + ", ".join(topics) + "."


def _sources_answer(sources: list[dict[str, Any]]) -> str:
    if not sources:
        return "Ainda não há fontes de uma resposta anterior nesta sessão."
    lines = ["Fontes da resposta anterior:"]
    for source in sources:
        lines.append(
            f"[{source['source_id']}] {source.get('source_url') or 'fonte sem URL'} "
            f"(chunk_id={source.get('chunk_id')}; tópicos={source.get('topic')})"
        )
    return "\n".join(lines)


def _use_llm() -> bool:
    flag = os.getenv("TUTOR_USE_LLM")
    if flag is not None:
        return flag.strip().lower() not in {"0", "false", "no", "off"}
    legacy = os.getenv("TUTOR_USE_LMSTUDIO")
    if legacy is not None:
        return legacy == "1"
    return True


def _deterministic_answer(state: TutorState) -> str:
    skill = state.get("skill")
    evidence = state.get("selected_evidence", [])
    if skill == "tutor-simulado":
        return deterministic_simulado_answer(state.get("user_input", ""), evidence)
    if skill == "tutor-revisa":
        return deterministic_revisa_answer(state.get("user_input", ""), evidence, state.get("memory", {}))
    return deterministic_explain_answer(state.get("user_input", ""), evidence, state.get("memory", {}))


def _deterministic_fallback(state: TutorState, errors: list[str], reason: str) -> dict[str, Any]:
    errors.append(f"{reason}; resposta determinística usada")
    return {"answer": _deterministic_answer(state), "errors": errors}


def _repair_llm_answer(answer: str, skill: str, citations: list[dict[str, Any]], user_input: str = "") -> str:
    repaired = answer.replace("**", "").strip()
    replacements = {
        "Alternativa correta:": "Alternativa:",
        "Lacunas:": "Lacunas percebidas:",
        "Recomendação:": "Recomendação de revisão:",
    }
    for old, new in replacements.items():
        repaired = repaired.replace(old, new)
    if skill == "tutor-explica" and "Limite da resposta:" not in repaired:
        repaired += "\n\nLimite da resposta:\nA resposta foi limitada às evidências retornadas pelo MCP."
    if skill == "tutor-revisa" and _starts_review(user_input):
        repaired = _replace_evaluation(
            repaired,
            "Ainda não avaliei uma resposta sua; responda à pergunta para eu apontar acertos e lacunas.",
        )
    if skill == "tutor-revisa":
        repaired = _ensure_question_section(repaired, citations)
    if citations and "Fontes:" not in repaired:
        repaired = _append_sources(repaired, citations)
    return repaired


def _starts_review(text: str) -> bool:
    lower = text.lower()
    return any(trigger in lower for trigger in ("quero revisar", "faça perguntas", "teste meu conhecimento", "vamos revisar"))


def _replace_evaluation(answer: str, evaluation: str) -> str:
    start = answer.find("Avaliação:")
    if start == -1:
        return answer
    body_start = start + len("Avaliação:")
    next_positions = [
        pos
        for title in ("Lacunas percebidas:", "Recomendação de revisão:", "Fontes:")
        if (pos := answer.find(title, body_start)) != -1
    ]
    end = min(next_positions) if next_positions else len(answer)
    return answer[:start] + f"Avaliação:\n{evaluation}\n\n" + answer[end:].lstrip()


def _ensure_question_section(answer: str, citations: list[dict[str, Any]]) -> str:
    start = answer.find("Pergunta:")
    if start == -1:
        return answer
    body_start = start + len("Pergunta:")
    end = answer.find("Avaliação:", body_start)
    question = answer[body_start:end if end != -1 else len(answer)]
    if "?" in question:
        return answer
    topic = ((citations[0].get("topics") or ["tópico recuperado"])[0] if citations else "tópico recuperado")
    replacement = f"Pergunta:\nExplique, com suas palavras, o ponto central sobre {topic} apresentado na fonte [S1].\n\n"
    return replacement + (answer[end:].lstrip() if end != -1 else answer[body_start:].lstrip())


def _append_sources(answer: str, citations: list[dict[str, Any]]) -> str:
    return answer.rstrip() + "\n\nFontes:\n" + citation_lines(citations)


def _answer_has_required_shape(skill: str, answer: str) -> bool:
    if skill == "tutor-simulado":
        if answer.strip().startswith("Alternativa:"):
            return "Justificativa curta:" in answer and "Fontes:" in answer
        return answer.strip().startswith("Resposta:") and "Fontes:" in answer
    if skill == "tutor-revisa":
        return all(part in answer for part in ("Pergunta:", "Avaliação:", "Lacunas", "Recomendação", "Fontes:"))
    return all(part in answer for part in ("Resposta curta:", "Explicação:", "Fontes:", "Limite da resposta:"))


def _memory_signals(context: dict[str, Any]) -> list[str]:
    signals = []
    if context.get("pedagogical_level") and context.get("pedagogical_level") != "unknown":
        signals.append("pedagogical_level")
    if context.get("topic_mastery"):
        signals.append("topic_mastery")
    if context.get("frequent_doubts"):
        signals.append("frequent_doubts")
    return signals


def _update_learning_memory(memory: MemoryStore, state: TutorState) -> None:
    discipline = state.get("discipline")
    topics = []
    for citation in state.get("citations", []):
        topics.extend(citation.get("topics") or [])
    topic = topics[0] if topics else "escopo-indefinido"
    text = state.get("user_input", "").lower()
    if state.get("skill") == "tutor-revisa":
        level = "low" if any(word in text for word in ("não sei", "errado", "dúvida", "nao sei")) else "medium"
        memory.update_topic_mastery(
            state["user_id"],
            discipline=discipline,
            topic=topic,
            mastery_level=level,
            evidence=state.get("answer", "")[:240],
        )
        if level == "low":
            memory.register_frequent_doubt(
                state["user_id"],
                discipline=discipline,
                topic=topic,
                doubt_summary="dificuldade em revisão ativa",
            )
    elif any(word in text for word in ("não entendi", "nao entendi", "dúvida", "duvida")):
        memory.update_topic_mastery(
            state["user_id"],
            discipline=discipline,
            topic=topic,
            mastery_level="low",
            evidence=state.get("user_input", "")[:240],
        )
        memory.register_frequent_doubt(
            state["user_id"],
            discipline=discipline,
            topic=topic,
            doubt_summary="pedido de explicação adicional",
        )
