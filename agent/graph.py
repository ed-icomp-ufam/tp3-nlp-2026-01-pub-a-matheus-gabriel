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
        selected = rerank_chunks(state.get("user_input", ""), state.get("chunks", []), state.get("topics", {}), limit=3)
        if not evidence_sufficient(selected):
            selected = []
        return {"selected_evidence": selected}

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
        if not state.get("selected_evidence"):
            return {
                "answer": SAFE_REFUSAL,
                "model": model,
                "temperature": DEFAULT_TEMPERATURE,
                "errors": errors + ["evidência insuficiente"],
            }
        if os.getenv("TUTOR_USE_LMSTUDIO") == "1":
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
                errors.append(f"LM Studio indisponível; resposta determinística usada: {exc}")
        answer = _deterministic_answer(state)
        return {"answer": answer, "model": model, "temperature": DEFAULT_TEMPERATURE, "errors": errors}

    async def validate_citations(state: TutorState) -> dict[str, Any]:
        answer = state.get("answer", "")
        citations = state.get("citations", [])
        if answer == SAFE_REFUSAL:
            return {}
        result = validate_citation_ids(answer, citations)
        if result["valid"]:
            return {}
        errors = list(state.get("errors", []))
        errors.append(f"citações inválidas removidas: {result['invalid']}")
        return {"answer": strip_invalid_citations(answer, citations), "errors": errors}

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


def _deterministic_answer(state: TutorState) -> str:
    skill = state.get("skill")
    evidence = state.get("selected_evidence", [])
    if skill == "tutor-simulado":
        return deterministic_simulado_answer(state.get("user_input", ""), evidence)
    if skill == "tutor-revisa":
        return deterministic_revisa_answer(state.get("user_input", ""), evidence, state.get("memory", {}))
    return deterministic_explain_answer(state.get("user_input", ""), evidence, state.get("memory", {}))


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
