"""LangGraph orchestration for the academic tutor."""

from __future__ import annotations

import os
import json
import re
import time
from typing import Any

from langgraph.graph import END, StateGraph

from agent.intent import classify_intent
from agent.llm import DEFAULT_TEMPERATURE, build_chat_model, get_llm_config
from agent.logging_utils import append_jsonl, execution_record
from agent.mcp_client import ContentMCPClient, MCPContractError
from agent.memory import MemoryStore
from agent.prompts import (
    deterministic_explain_answer,
    deterministic_revisa_answer,
    deterministic_simulado_answer,
    evidence_has_list_limits,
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
    first_sentence,
    normalize_text,
    plan_queries,
    rerank_evidence as rerank_chunks,
    resolve_topic_context,
    strip_invalid_citations,
    validate_citation_ids,
)
from agent.state import TutorState


def build_graph(
    *,
    client: ContentMCPClient | None = None,
    memory_store: MemoryStore | None = None,
):
    mcp_client = client or ContentMCPClient()
    memory = memory_store or MemoryStore()

    async def init_turn(state: TutorState) -> dict[str, Any]:
        return {"seed": SEED, "started_at": str(time.perf_counter())}

    async def load_memory(state: TutorState) -> dict[str, Any]:
        context = memory.get_prompt_context(
            state["user_id"],
            session_id=state.get("session_id"),
            discipline=state.get("discipline"),
        )
        signals = _memory_signals(context)
        return {"memory": context, "memory_signals_used": signals}

    async def build_session_context(state: TutorState) -> dict[str, Any]:
        memory_context = state.get("memory", {})
        pending_review = memory_context.get("pending_review")
        recent_messages = _compact_messages(memory_context.get("recent_messages", []))
        last_sources = memory.get_last_answer_sources(state["user_id"], state.get("session_id"))
        topic_sequence = memory.get_session_topics(state["user_id"], state.get("session_id"))
        last_topic = ""
        if topic_sequence:
            last_topic = str(topic_sequence[-1].get("topic_id") or "")
        elif last_sources:
            last_topic = str(last_sources[0].get("topic") or "").split(",")[0].strip()
        elif pending_review:
            last_topic = str(pending_review.get("topic") or "")
        session_context = {
            "recent_messages": recent_messages,
            "last_sources": last_sources[:3],
            "last_topic": last_topic,
            "topic_sequence": topic_sequence,
            "first_topic": topic_sequence[0] if topic_sequence else None,
            "second_topic": topic_sequence[1] if len(topic_sequence) > 1 else None,
            "pending_review": pending_review,
        }
        return {"session_context": session_context, "pending_review": pending_review}

    async def route_skill(state: TutorState) -> dict[str, Any]:
        result = await classify_intent(state.get("user_input", ""), state.get("topics", {}), state.get("session_context", {}))
        return {
            "skill": result["skill"],
            "intent": result["intent"],
            "intent_source": result["intent_source"],
            "pending_review_action": result["pending_review_action"],
            "normalized_input": result["normalized_query"],
            "topic_hint": result.get("topic_hint", ""),
        }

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
        if state.get("pending_review_action") == "cancel":
            return {"queries": []}
        ordinal_plan = _ordinal_topic_plan(state)
        if ordinal_plan:
            return ordinal_plan
        pending = state.get("pending_review") or {}
        topic_hint = (
            pending.get("topic")
            if state.get("pending_review_action") in {"answer", "clarification", "hint"}
            else state.get("topic_hint")
        )
        topic_context = resolve_topic_context(
            state.get("normalized_input") or state.get("user_input", ""),
            state.get("topics", {}),
            topic_hint=topic_hint,
            session_context=state.get("session_context", {}),
        )
        return {
            "topic_context": topic_context,
            "input_corrections": topic_context.get("corrections", []),
            "queries": plan_queries(
                state.get("normalized_input") or state.get("user_input", ""),
                state.get("topics", {}),
                topic_context=topic_context,
            ),
        }

    async def retrieve_evidence(state: TutorState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        chunks: list[dict[str, Any]] = []
        corpus_hash = state.get("corpus_hash")
        for query in state.get("queries", [])[:5]:
            try:
                data = await mcp_client.corpus_query(query, k=5, filters=None)
                corpus_hash = corpus_hash or data.get("corpus_hash")
                chunks.extend(data.get("chunks", []))
            except (MCPContractError, Exception) as exc:
                errors.append(f"corpus_query falhou para '{query}': {exc}")
        return {"chunks": dedupe_chunks(chunks), "corpus_hash": corpus_hash, "errors": errors}

    async def rerank_evidence(state: TutorState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        rank_text = " ".join(
            part
            for part in (
                state.get("user_input", ""),
                state.get("normalized_input", ""),
                state.get("topic_context", {}).get("topic_name", ""),
            )
            if part
        )
        selected = rerank_chunks(rank_text, state.get("chunks", []), state.get("topics", {}), limit=3)
        selected = _filter_by_topic(selected, state.get("topic_context", {}))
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
        selected = state.get("selected_evidence", [])
        if state.get("skill") == "tutor-revisa":
            selected = selected[:2]
        citations = assign_source_ids(selected)
        memory_context = state.get("memory", {})
        if state.get("skill") == "tutor-simulado":
            prompt = build_simulado_prompt(
                user_input=state["user_input"],
                evidence=citations,
                memory=memory_context,
                session_context=state.get("session_context", {}),
            )
        elif state.get("skill") == "tutor-revisa":
            prompt = build_revisa_prompt(
                user_input=state["user_input"],
                evidence=citations,
                memory=memory_context,
                session_context=state.get("session_context", {}),
                pending_review_action=state.get("pending_review_action", "none"),
                intent=state.get("intent", ""),
                topic_context=state.get("topic_context", {}),
            )
        else:
            prompt = build_explain_prompt(
                user_input=state["user_input"],
                evidence=citations,
                memory=memory_context,
                session_context=state.get("session_context", {}),
                topic_context=state.get("topic_context", {}),
                pending_review_action=state.get("pending_review_action", "none"),
            )
        return {"citations": citations, "selected_evidence": citations, "prompt": prompt}

    async def generate_answer(state: TutorState) -> dict[str, Any]:
        errors = list(state.get("errors", []))
        model = get_llm_config()
        if _is_greeting(state.get("user_input", "")):
            return {
                "answer": _greeting_answer(state),
                "answer_origin": "system",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if _asks_scope(state.get("user_input", "")):
            return {
                "answer": _scope_answer(state),
                "answer_origin": "system",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if _asks_sources(state.get("user_input", "")):
            last_sources = memory.get_last_answer_sources(state["user_id"], state.get("session_id"))
            source_citations = _stored_sources_as_citations(last_sources)
            return {
                "answer": _sources_answer(source_citations),
                "answer_origin": "system",
                "citations": source_citations,
                "selected_evidence": source_citations,
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if state.get("pending_review_action") == "cancel":
            return {
                "answer": "Revisão pendente cancelada. Posso continuar com outro tópico quando quiser.",
                "answer_origin": "system",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if state.get("pending_review_action") == "hint":
            return {
                "answer": _deterministic_answer(state),
                "answer_origin": "deterministic",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if not state.get("selected_evidence"):
            return {
                "answer": SAFE_REFUSAL,
                "answer_origin": "safe_refusal",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors + ["evidência insuficiente"],
            }
        if state.get("skill") == "tutor-explica" and _asks_absolute_importance_question(state.get("user_input", "")):
            return {
                "answer": _deterministic_answer(state),
                "answer_origin": "deterministic",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if state.get("skill") == "tutor-simulado":
            return {
                "answer": _deterministic_answer(state),
                "answer_origin": "deterministic",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if state.get("skill") == "tutor-explica" and evidence_has_list_limits(state.get("selected_evidence", [])[:1]):
            return {
                "answer": _deterministic_answer(state),
                "answer_origin": "deterministic",
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors,
            }
        if _use_llm():
            try:
                llm = build_chat_model()
                result = await llm.ainvoke(state.get("prompt", []))
                return {
                    "answer": result.content if hasattr(result, "content") else str(result),
                    "answer_origin": "llm",
                    "model": model,
                    "temperature": DEFAULT_TEMPERATURE,
                    "errors": errors,
                }
            except Exception as exc:
                errors.append(f"LLM indisponível; resposta determinística usada: {exc}")
        answer = _deterministic_answer(state)
        return {"answer": answer, "answer_origin": "deterministic", "model": model, "temperature": DEFAULT_TEMPERATURE, "errors": errors}

    async def validate_citations(state: TutorState) -> dict[str, Any]:
        answer = state.get("answer", "")
        citations = state.get("citations", [])
        if (
            _is_greeting(state.get("user_input", ""))
            or _asks_scope(state.get("user_input", ""))
            or _asks_sources(state.get("user_input", ""))
            or state.get("pending_review_action") == "cancel"
        ):
            return {}
        if answer == SAFE_REFUSAL:
            return {}
        errors = list(state.get("errors", []))
        from_llm = state.get("answer_origin") == "llm"
        repaired = _repair_llm_answer(answer, state, citations)
        if repaired != answer:
            answer = repaired
            if from_llm:
                errors.append("LLM normalizado para o formato obrigatório")
        if _review_question_mode(state) or state.get("pending_review_action") == "hint":
            result = validate_citation_ids(answer, citations)
            if result["used"]:
                return _deterministic_fallback(state, errors, "resposta de revisão inicial/dica citou fontes")
            if not _answer_has_required_shape(state, answer):
                return _deterministic_fallback(state, errors, "LLM não seguiu o formato obrigatório")
            if answer == state.get("answer", "") and errors == state.get("errors", []):
                return {}
            return {"answer": answer, "errors": errors}
        if answer.strip().lower().startswith("recusa segura") and citations:
            return _deterministic_fallback(state, errors, "LLM recusou apesar de haver evidência selecionada")
        result = validate_citation_ids(answer, citations)
        if result["invalid"]:
            answer = strip_invalid_citations(answer, citations)
            errors.append(f"citações inválidas removidas: {result['invalid']}")
            result = validate_citation_ids(answer, citations)
        if not result["used"] and citations:
            answer = _append_sources(answer, citations)
            errors.append("fontes anexadas à resposta do LLM")
            result = validate_citation_ids(answer, citations)
        if not _answer_has_required_shape(state, answer):
            return _deterministic_fallback(state, errors, "LLM não seguiu o formato obrigatório")
        if _needs_absolute_importance_fallback(state, answer):
            return _deterministic_fallback(state, errors, "LLM não negou explicitamente a afirmação absoluta")
        if from_llm and _explain_answer_too_loose(state, answer):
            return _deterministic_fallback(state, errors, "LLM acrescentou detalhes pouco sustentados pela evidência")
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
            metadata={
                "errors": state.get("errors", []),
                "topic_context": state.get("topic_context", {}),
                "topic_ids": sorted(_state_topic_ids(state)),
            },
        )
        if state.get("citations"):
            memory.save_answer_sources(answer_message_id, state.get("citations", []))
        if state.get("pending_review_action") == "cancel":
            memory.cancel_review(session_id)
        elif state.get("pending_review_action") == "answer":
            memory.complete_review(session_id)
        elif state.get("pending_review_action") == "new_request" and state.get("skill") == "tutor-explica":
            memory.cancel_review(session_id)
        elif state.get("skill") == "tutor-revisa" and state.get("intent") == "start_review" and state.get("citations"):
            memory.save_pending_review(
                session_id,
                state["user_id"],
                topic=_review_topic(state),
                question=_extract_question(state.get("answer", "")),
                evidence=state.get("citations", []),
                expected_points=_expected_points(state),
            )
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
    graph.add_node("init_turn", init_turn)
    graph.add_node("load_memory", load_memory)
    graph.add_node("build_session_context", build_session_context)
    graph.add_node("route_skill", route_skill)
    graph.add_node("discover_topics", discover_topics)
    graph.add_node("plan_query", plan_query)
    graph.add_node("retrieve_evidence", retrieve_evidence)
    graph.add_node("rerank_evidence", rerank_evidence)
    graph.add_node("build_prompt", build_prompt)
    graph.add_node("generate_answer", generate_answer)
    graph.add_node("validate_citations", validate_citations)
    graph.add_node("update_memory", update_memory)
    graph.add_node("write_logs", write_logs)
    graph.set_entry_point("init_turn")
    graph.add_edge("init_turn", "discover_topics")
    graph.add_edge("discover_topics", "load_memory")
    graph.add_edge("load_memory", "build_session_context")
    graph.add_edge("build_session_context", "route_skill")
    graph.add_edge("route_skill", "plan_query")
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
    clean = normalize_text(text)
    if "fontes" not in clean:
        return False
    previous_markers = ("resposta anterior", "ultima resposta")
    return any(marker in clean for marker in previous_markers)


def _ordinal_topic_plan(state: TutorState) -> dict[str, Any]:
    clean = normalize_text(state.get("user_input", ""))
    records = [topic for topic in state.get("topics", {}).get("topics", []) if isinstance(topic, dict)]
    if not records:
        return {}
    session_context = state.get("session_context", {})
    topic_sequence = [topic for topic in session_context.get("topic_sequence", []) if isinstance(topic, dict)]
    first = _topic_record_from_memory(topic_sequence[0], records) if topic_sequence else records[0]
    second = (
        _topic_record_from_memory(topic_sequence[1], records)
        if len(topic_sequence) > 1
        else (_first_topic_not_in_sequence(records, topic_sequence) if topic_sequence else (records[1] if len(records) > 1 else None))
    )
    mentions_first = any(marker in clean for marker in ("primeiro topico", "primeiro conceito", "topico explicado"))
    mentions_second = any(marker in clean for marker in ("segundo topico", "segundo conceito", "diferente do anterior", "segundo"))
    if mentions_first and mentions_second and second:
        names = [_topic_name(first), _topic_name(second)]
        ids = [_topic_id(first), _topic_id(second)]
        expanded = " ".join([*names, *ids]).strip()
        return {
            "topic_context": {
                "topic_id": "",
                "topic_name": "; ".join(name for name in names if name),
                "source": "ordinal-pair",
                "normalized_input": clean,
                "expanded_query": expanded,
                "corrections": [],
            },
            "input_corrections": [],
            "queries": [item for item in [names[0], ids[0], names[1], ids[1], expanded] if item],
        }
    if mentions_second and second:
        return _single_ordinal_topic_plan(second, clean, source="session-ordinal" if topic_sequence else "ordinal")
    if mentions_first:
        return _single_ordinal_topic_plan(first, clean, source="session-ordinal" if topic_sequence else "ordinal")
    return {}


def _single_ordinal_topic_plan(topic: dict[str, Any], clean_input: str, *, source: str = "ordinal") -> dict[str, Any]:
    topic_id = _topic_id(topic)
    topic_name = _topic_name(topic)
    expanded = " ".join(part for part in (topic_name, topic_id) if part)
    return {
        "topic_context": {
            "topic_id": topic_id,
            "topic_name": topic_name,
            "source": source,
            "normalized_input": clean_input,
            "expanded_query": expanded,
            "corrections": [],
        },
        "input_corrections": [],
        "queries": [item for item in (topic_name, topic_id, expanded) if item],
    }


def _topic_record_from_memory(topic_info: dict[str, Any], records: list[dict[str, Any]]) -> dict[str, Any]:
    topic_id = str(topic_info.get("topic_id") or "")
    for record in records:
        if _topic_id(record) == topic_id:
            return record
    return {"topic_id": topic_id, "name": str(topic_info.get("topic_name") or topic_id)}


def _first_topic_not_in_sequence(records: list[dict[str, Any]], topic_sequence: list[dict[str, Any]]) -> dict[str, Any] | None:
    seen = {str(topic.get("topic_id") or "") for topic in topic_sequence}
    for record in records:
        if _topic_id(record) not in seen:
            return record
    return None


def _topic_id(topic: dict[str, Any]) -> str:
    return str(topic.get("topic_id") or "")


def _topic_name(topic: dict[str, Any]) -> str:
    return str(topic.get("name") or topic.get("topic_id") or "")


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
        return f"A base de estudo conectada informa a disciplina {discipline}, mas não retornou tópicos listáveis."
    return "Posso ajudar com " + discipline + ". Tópicos disponíveis: " + ", ".join(topics) + "."


def _sources_answer(sources: list[dict[str, Any]]) -> str:
    if not sources:
        return "Ainda não há fontes de uma resposta anterior nesta sessão."
    lines = ["Fontes da resposta anterior:"]
    for source in sources:
        claim = _source_claim(source)
        lines.append(f"[{source['source_id']}] {source.get('source_url') or 'fonte sem URL'} - sustenta: {claim}")
    return "\n".join(lines)


def _source_claim(source: dict[str, Any]) -> str:
    parsed = _source_metadata(source)
    text = str(parsed.get("text") or source.get("text") or "")
    if text:
        return first_sentence(text, 220)
    topic = str(source.get("topic") or ", ".join(source.get("topics", [])) or "").strip()
    if topic:
        return f"a explicação sobre {topic}"
    return "a explicação citada na resposta anterior"


def _stored_sources_as_citations(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    citations = []
    for source in sources:
        metadata = _source_metadata(source)
        citation = dict(metadata)
        citation.update(
            {
                "source_id": source.get("source_id"),
                "chunk_id": source.get("chunk_id"),
                "source_url": source.get("source_url"),
                "corpus_hash": source.get("corpus_hash"),
                "evaluator_score": source.get("evaluator_score"),
                "topic": source.get("topic"),
                "topics": _source_topics(source, metadata),
                "text": metadata.get("text") or source.get("text", ""),
            }
        )
        citations.append(citation)
    return citations


def _source_metadata(source: dict[str, Any]) -> dict[str, Any]:
    metadata = source.get("metadata_json")
    if isinstance(metadata, str) and metadata.strip():
        try:
            data = json.loads(metadata)
        except json.JSONDecodeError:
            return {}
        return data if isinstance(data, dict) else {}
    elif isinstance(metadata, dict):
        return metadata
    return {}


def _source_topics(source: dict[str, Any], metadata: dict[str, Any]) -> list[str]:
    topics = metadata.get("topics") or source.get("topics")
    if isinstance(topics, list):
        return [str(topic) for topic in topics if str(topic)]
    topic = str(source.get("topic") or "").strip()
    return [part.strip() for part in topic.split(",") if part.strip()]


def _compact_messages(messages: list[dict[str, Any]], limit: int = 6) -> list[dict[str, str]]:
    compact = []
    for row in messages[-limit:]:
        compact.append(
            {
                "role": str(row.get("role", "")),
                "skill": str(row.get("skill", "")),
                "content": " ".join(str(row.get("content", "")).split())[:240],
            }
        )
    return compact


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
        return deterministic_revisa_answer(
            state.get("user_input", ""),
            evidence,
            state.get("memory", {}),
            session_context=state.get("session_context", {}),
            pending_review_action=state.get("pending_review_action", "none"),
            intent=state.get("intent", ""),
            topic_context=state.get("topic_context", {}),
        )
    return deterministic_explain_answer(
        state.get("user_input", ""),
        evidence,
        state.get("memory", {}),
        pending_review_action=state.get("pending_review_action", "none"),
    )


def _deterministic_fallback(state: TutorState, errors: list[str], reason: str) -> dict[str, Any]:
    errors.append(f"{reason}; resposta determinística usada")
    answer = _deterministic_answer(state)
    citations = state.get("citations", [])
    if state.get("skill") == "tutor-explica" and citations and "Fontes:" in answer:
        answer = _replace_sources_section(answer, citations, include_support=True)
    return {"answer": answer, "answer_origin": "deterministic", "errors": errors}


def _repair_llm_answer(answer: str, state: TutorState, citations: list[dict[str, Any]]) -> str:
    skill = state.get("skill", "")
    repaired = answer.replace("**", "").strip()
    replacements = {
        "Alternativa correta:": "Alternativa:",
        "Lacunas:": "Lacunas percebidas:",
        "Recomendação:": "Recomendação de revisão:",
        "Orientação:": "Como responder:",
    }
    for old, new in replacements.items():
        repaired = repaired.replace(old, new)
    explain_sources = skill == "tutor-explica"
    if explain_sources:
        repaired = _normalize_explain_section_titles(repaired)
    if skill == "tutor-revisa" and not _review_question_mode(state):
        repaired = _ensure_question_section(repaired, citations)
    if skill == "tutor-revisa" and not _review_question_mode(state) and state.get("pending_review_action") != "hint":
        repaired = _replace_or_append_material(repaired, citations)
    elif citations and "Fontes:" in repaired:
        repaired = _replace_sources_section(repaired, citations, include_support=explain_sources)
    elif citations and "Fontes:" not in repaired and not _review_question_mode(state) and state.get("pending_review_action") != "hint":
        repaired = _append_sources(repaired, citations, include_support=explain_sources)
    if explain_sources and citations:
        repaired = _ensure_explain_body_citations(repaired, citations)
    return repaired


def _normalize_explain_section_titles(answer: str) -> str:
    patterns = (
        (r"(?im)^[ \t]*(?:#{1,6}\s*)?(?:[-*]\s*)?resposta\s+curta\s*[:：-]\s*", "Resposta curta:\n"),
        (r"(?im)^[ \t]*(?:#{1,6}\s*)?(?:[-*]\s*)?explica[cç][aã]o\s*[:：-]\s*", "Explicação:\n"),
        (
            r"(?im)^[ \t]*(?:#{1,6}\s*)?(?:[-*]\s*)?fontes?(?:\s+(?:consultadas|usadas|citadas))?\s*[:：-]\s*",
            "Fontes:\n",
        ),
    )
    normalized = answer
    for pattern, replacement in patterns:
        normalized = re.sub(pattern, replacement, normalized)
    return normalized


def _ensure_question_section(answer: str, citations: list[dict[str, Any]]) -> str:
    start = answer.find("Pergunta:")
    if start == -1:
        return answer
    body_start = start + len("Pergunta:")
    end = answer.find("Avaliação:", body_start)
    question = answer[body_start:end if end != -1 else len(answer)].strip()
    if question:
        return answer
    topic = ((citations[0].get("topics") or ["tópico recuperado"])[0] if citations else "tópico recuperado")
    replacement = f"Pergunta:\nExplique, com suas palavras, o ponto central sobre {topic}.\n\n"
    return replacement + (answer[end:].lstrip() if end != -1 else answer[body_start:].lstrip())


def _append_sources(answer: str, citations: list[dict[str, Any]], *, include_support: bool = False) -> str:
    lines = _citation_lines_with_support(citations) if include_support else citation_lines(citations)
    return answer.rstrip() + "\n\nFontes:\n" + lines


def _replace_sources_section(answer: str, citations: list[dict[str, Any]], *, include_support: bool = False) -> str:
    start = answer.find("Fontes:")
    if start == -1:
        return _append_sources(answer, citations, include_support=include_support)
    lines = _citation_lines_with_support(citations) if include_support else citation_lines(citations)
    return answer[:start].rstrip() + "\n\nFontes:\n" + lines


def _citation_lines_with_support(citations: list[dict[str, Any]]) -> str:
    lines = []
    for citation in citations:
        url = citation.get("source_url", "fonte sem URL")
        support = first_sentence(str(citation.get("text", "")), 160)
        suffix = f" - sustenta: {support}" if support else ""
        lines.append(f"[{citation['source_id']}] {url}{suffix}")
    return "\n".join(lines)


def _ensure_explain_body_citations(answer: str, citations: list[dict[str, Any]]) -> str:
    if not citations or answer == SAFE_REFUSAL:
        return answer
    source_id = str(citations[0].get("source_id") or "S1")
    section_titles = ("Resposta curta:", "Explicação:", "Exemplo:", "Aplicação ao pedido:", "Fontes:")
    updated = answer
    for title in ("Explicação:", "Resposta curta:"):
        start = updated.find(title)
        if start == -1:
            continue
        body_start = start + len(title)
        next_positions = [
            pos
            for other in section_titles
            if other != title and (pos := updated.find(other, body_start)) != -1
        ]
        end = min(next_positions) if next_positions else len(updated)
        section = updated[body_start:end]
        if "[S" in section or not section.strip():
            continue
        updated = updated[:body_start] + _append_citation_to_section(section, source_id) + updated[end:]
    return updated


def _append_citation_to_section(section: str, source_id: str) -> str:
    trailing_ws_len = len(section) - len(section.rstrip())
    trailing = section[len(section) - trailing_ws_len :] if trailing_ws_len else ""
    core = section.rstrip()
    return f"{core} [{source_id}]{trailing}"


def _replace_or_append_material(answer: str, citations: list[dict[str, Any]]) -> str:
    material = "Material para revisar:\n" + citation_lines([item for item in citations if item.get("source_url")])
    if material.endswith(":\n"):
        return answer
    starts = [pos for title in ("Material para revisar:", "Fontes:") if (pos := answer.find(title)) != -1]
    if not starts:
        return answer.rstrip() + "\n\n" + material
    return answer[: min(starts)].rstrip() + "\n\n" + material


def _answer_has_required_shape(state: TutorState, answer: str) -> bool:
    skill = state.get("skill", "")
    if _has_internal_terms(answer):
        return False
    if skill == "tutor-simulado":
        if _simulado_answer_is_question(answer):
            return False
        if answer.strip().startswith("Alternativa:"):
            return "Justificativa curta:" in answer and "Fontes:" in answer
        return answer.strip().startswith("Resposta:") and "Fontes:" in answer
    if skill == "tutor-revisa":
        has_meta_instruction = any(
            phrase.lower() in answer.lower()
            for phrase in ("peça ao aluno", "o aluno deve", "a resposta do aluno")
        )
        if has_meta_instruction:
            return False
        if state.get("pending_review_action") == "hint":
            return answer.strip().startswith("Dica:") and not any(
                part in answer for part in ("Pergunta:", "Avaliação:", "Fontes:", "Material para revisar:", "[S")
            ) and not _generic_review_hint(state, answer)
        if _review_question_mode(state):
            forbidden = (
                "Como responder:",
                "Fontes:",
                "Material para revisar:",
                "Avaliação:",
                "Lacunas percebidas:",
                "Recomendação de revisão:",
                "[S",
            )
            return answer.strip().startswith("Pergunta:") and answer.count("Pergunta:") == 1 and not any(part in answer for part in forbidden)
        required = ("Avaliação:", "O que você acertou:", "Resposta esperada:", "Próximo passo:", "Material para revisar:")
        forbidden = (
            "Lacunas percebidas:",
            "Pontos corretos:",
            "O que faltou:",
            "Recomendação de revisão:",
            "MCP",
            "chunk",
            "corpus",
        )
        lowered = answer.lower()
        expected = state.get("pending_review", {}).get("expected_points") or _expected_points(state)
        needs_adjustment = state.get("pending_review_action") == "answer" and not _review_answer_covers_expected(
            normalize_text(state.get("user_input", "")),
            expected,
        )
        return (
            all(part in answer for part in required)
            and (not needs_adjustment or "O que ajustar:" in answer)
            and not any(part in answer for part in forbidden)
            and "sua resposta foi comparada" not in lowered
            and "pontos esperados" not in lowered
            and "critérios esperados" not in lowered
            and "criterios esperados" not in lowered
            and not _review_false_missing_claim(state, answer)
        )
    return all(part in answer for part in ("Resposta curta:", "Explicação:", "Fontes:"))


def _needs_absolute_importance_fallback(state: TutorState, answer: str) -> bool:
    if state.get("skill") != "tutor-explica":
        return False
    question = normalize_text(state.get("user_input", ""))
    if not (
        "sempre" in question
        and "mais importante" in question
        and "primeiro topico" in question
        and "segundo" in question
    ):
        return False
    normalized_answer = normalize_text(answer)
    denies_absolute = any(
        marker in normalized_answer
        for marker in (
            "nao e possivel afirmar",
            "nao posso afirmar",
            "nao da para afirmar",
            "nao ha evidencia",
            "sem evidencia direta",
            "sem suporte",
        )
    )
    faces_phrase = "sempre" in normalized_answer and "mais importante" in normalized_answer
    return not (denies_absolute and faces_phrase)


def _asks_absolute_importance_question(text: str) -> bool:
    question = normalize_text(text)
    return (
        "sempre" in question
        and "mais importante" in question
        and "primeiro topico" in question
        and "segundo" in question
    )


def _explain_answer_too_loose(state: TutorState, answer: str) -> bool:
    if state.get("skill") != "tutor-explica" or answer == SAFE_REFUSAL:
        return False
    evidence_text = " ".join(str(item.get("text", "")) for item in state.get("selected_evidence", []))
    if not evidence_text.strip():
        return False
    body = answer.split("Fontes:", 1)[0]
    answer_terms = _content_terms(normalize_text(body)) - _pedagogical_terms()
    evidence_terms = _content_terms(normalize_text(evidence_text)) | _content_terms(normalize_text(state.get("user_input", "")))
    if not answer_terms:
        return False
    unsupported = answer_terms - evidence_terms
    unsupported_ratio = len(unsupported) / max(len(answer_terms), 1)
    return len(unsupported) >= 8 and unsupported_ratio >= 0.30


def _pedagogical_terms() -> set[str]:
    return {
        "afirma",
        "afirmar",
        "apenas",
        "base",
        "central",
        "citado",
        "citada",
        "citadas",
        "citados",
        "cita",
        "conceito",
        "conclusao",
        "conclusão",
        "cada",
        "curta",
        "define",
        "definicao",
        "definição",
        "detalhe",
        "detalha",
        "detalhada",
        "detalhado",
        "detalhes",
        "direta",
        "essa",
        "esse",
        "evidencia",
        "evidência",
        "explicar",
        "explicacao",
        "explicação",
        "falta",
        "faltam",
        "fonte",
        "fontes",
        "frase",
        "geral",
        "hierarquia",
        "ideia",
        "importante",
        "informa",
        "informar",
        "item",
        "itens",
        "limite",
        "lista",
        "listar",
        "mecanismo",
        "movimento",
        "necessaria",
        "necessária",
        "necessario",
        "necessário",
        "nomear",
        "pergunta",
        "principal",
        "recuperada",
        "resposta",
        "segura",
        "separadamente",
        "sustenta",
        "tipo",
        "tipos",
        "tópico",
        "topico",
    }


def _memory_signals(context: dict[str, Any]) -> list[str]:
    signals = []
    if context.get("topic_mastery"):
        signals.append("topic_mastery")
    if context.get("frequent_doubts"):
        signals.append("frequent_doubts")
    if context.get("recent_messages"):
        signals.append("recent_messages")
    if context.get("pending_review"):
        signals.append("pending_review")
    return signals


def _extract_question(answer: str) -> str:
    start = answer.find("Pergunta:")
    if start == -1:
        return "Responda, com suas palavras, à pergunta de revisão proposta."
    body_start = start + len("Pergunta:")
    next_sections = [
        pos
        for title in (
            "Como responder:",
            "Avaliação:",
            "O que você acertou:",
            "O que ajustar:",
            "Resposta esperada:",
            "Próximo passo:",
            "Lacunas percebidas:",
            "Recomendação de revisão:",
            "Material para revisar:",
            "Fontes:",
        )
        if (pos := answer.find(title, body_start)) != -1
    ]
    end = min(next_sections) if next_sections else len(answer)
    question = answer[body_start : end if end != -1 else len(answer)].strip()
    return question or "Responda, com suas palavras, à pergunta de revisão proposta."


def _generic_review_hint(state: TutorState, answer: str) -> bool:
    lowered = answer.lower()
    if "pense nos termos centrais da pergunta" in lowered:
        return True
    pending = state.get("pending_review") or state.get("session_context", {}).get("pending_review") or {}
    question = str(pending.get("question") or "")
    if not question:
        return False
    normalized_answer = normalize_text(answer)
    normalized_question = normalize_text(question)
    if normalized_question and normalized_question in normalized_answer:
        return True
    question_terms = set(re.findall(r"[a-z0-9]{4,}", normalized_question))
    answer_terms = set(re.findall(r"[a-z0-9]{4,}", normalized_answer))
    return len(question_terms) >= 4 and len(question_terms & answer_terms) >= max(4, len(question_terms) - 1)


def _review_guidance_leaks_answer(answer: str, citations: list[dict[str, Any]]) -> bool:
    guidance = _section_between(answer, "Como responder:", ("Fontes:",))
    if len(guidance.split()) < 18 or not citations:
        return False
    evidence_text = first_sentence(str(citations[0].get("text", "")), 260)
    guidance_terms = _content_terms(guidance)
    evidence_terms = _content_terms(evidence_text)
    return len(guidance_terms & evidence_terms) >= 5


def _section_between(answer: str, title: str, next_titles: tuple[str, ...]) -> str:
    start = answer.find(title)
    if start == -1:
        return ""
    body_start = start + len(title)
    next_positions = [pos for next_title in next_titles if (pos := answer.find(next_title, body_start)) != -1]
    end = min(next_positions) if next_positions else len(answer)
    return answer[body_start:end].strip()


def _content_terms(text: str) -> set[str]:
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
        "envolvendo",
    }
    return {word.lower().strip(".,;:()[]") for word in text.split() if len(word.strip(".,;:()[]")) > 3} - stop


def _review_false_missing_claim(state: TutorState, answer: str) -> bool:
    if state.get("pending_review_action") != "answer":
        return False
    normalized_answer = normalize_text(answer)
    normalized_input = normalize_text(state.get("user_input", ""))
    expected = state.get("pending_review", {}).get("expected_points") or _expected_points(state)
    if _review_answer_covers_expected(normalized_input, expected) and any(
        marker in normalized_answer for marker in ("o que faltou", "nao mencionou", "nao incluiu", "faltou")
    ):
        return True
    terms = _content_terms(normalize_text(" ".join(expected)))
    for marker in ("nao mencionou", "nao incluiu", "faltou"):
        start = normalized_answer.find(marker)
        while start != -1:
            window = normalized_answer[start : start + 140]
            if any(term in normalized_input and term in window for term in terms):
                return True
            start = normalized_answer.find(marker, start + len(marker))
    return False


def _review_answer_covers_expected(normalized_input: str, expected: list[str]) -> bool:
    if not expected:
        return False
    answer_terms = _content_terms(normalized_input)
    for point in expected:
        terms = _content_terms(normalize_text(point))
        if terms and len(answer_terms & terms) < max(1, min(2, len(terms))):
            return False
    return True


def _has_internal_terms(answer: str) -> bool:
    lowered = answer.lower()
    return any(term in lowered for term in ("mcp", "chunk", "corpus", "get_chunk", "corpus_query"))


def _simulado_answer_is_question(answer: str) -> bool:
    match = re.search(r"^Alternativa:\s*(.+?)(?:\n|$)", answer.strip(), flags=re.IGNORECASE)
    if not match:
        return False
    value = match.group(1).strip()
    if not value:
        return True
    normalized = normalize_text(value)
    if normalized in {"indeterminada", "nao determinada", "não determinada"}:
        return False
    if value.endswith("?"):
        return True
    if normalized.startswith(("qual ", "quais ", "como ", "por que ", "porque ", "o que ")):
        return True
    return len(value) > 8 and not re.fullmatch(r"[A-Ea-e]", value)


def _review_topic(state: TutorState) -> str:
    topic_context = state.get("topic_context", {})
    if topic_context.get("topic_id"):
        return str(topic_context["topic_id"])
    for citation in state.get("citations", []):
        topics = citation.get("topics") or []
        if topics:
            return str(topics[0])
    return "escopo-indefinido"


def _state_topic_ids(state: TutorState) -> set[str]:
    topics = set()
    topic_context = state.get("topic_context", {})
    if topic_context.get("topic_id"):
        topics.add(str(topic_context["topic_id"]))
    for citation in state.get("citations", []):
        for topic in citation.get("topics") or []:
            topics.add(str(topic))
        if citation.get("topic"):
            for part in str(citation["topic"]).split(","):
                part = part.strip()
                if part:
                    topics.add(part)
    return {topic for topic in topics if topic}


def _expected_points(state: TutorState) -> list[str]:
    citations = state.get("citations", [])
    if not citations:
        return []
    text = str(citations[0].get("text", ""))
    sentences = [part.strip() for part in re.split(r"(?<=[.!?])\s+", text) if part.strip()]
    if not sentences:
        return []
    parts = [part.strip(" .") for part in sentences[0].split(",") if part.strip(" .")]
    if len(sentences) > 1:
        parts.append(sentences[1].strip(" ."))
    return parts[:8] or [first_sentence(text, 260)]


def _update_learning_memory(memory: MemoryStore, state: TutorState) -> None:
    discipline = state.get("discipline")
    topics = []
    for citation in state.get("citations", []):
        topics.extend(citation.get("topics") or [])
    topic = topics[0] if topics else "escopo-indefinido"
    text = state.get("user_input", "").lower()
    if state.get("skill") == "tutor-revisa":
        if _review_question_mode(state):
            return
        level = "low" if any(
            word in text
            for word in ("não sei", "nao sei", "errado", "errada", "dúvida", "duvida", "só chuva", "so chuva", "apenas chuva")
        ) else "medium"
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


def _filter_by_topic(chunks: list[dict[str, Any]], topic_context: dict[str, Any]) -> list[dict[str, Any]]:
    topic_id = str(topic_context.get("topic_id") or "")
    if not topic_id:
        return chunks
    matching = [chunk for chunk in chunks if topic_id in {str(topic) for topic in chunk.get("topics", [])}]
    if topic_context.get("source") in {"ordinal", "session-ordinal"}:
        strict = [chunk for chunk in matching if {str(topic) for topic in chunk.get("topics", [])} == {topic_id}]
        if strict:
            return strict
    return matching or chunks


def _review_question_mode(state: TutorState) -> bool:
    return state.get("intent") == "start_review" and state.get("pending_review_action") in {"none", "new_request"}
