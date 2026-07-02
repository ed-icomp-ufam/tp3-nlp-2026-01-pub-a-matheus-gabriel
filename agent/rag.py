"""Manual RAG helpers over MCP-returned chunks."""

from __future__ import annotations

import re
from typing import Any


SAFE_REFUSAL = "Não encontrei evidência suficiente no corpus conectado para responder com segurança."
SEED = 202601
STOPWORDS = {
    "a", "ao", "aos", "as", "com", "como", "da", "de", "do", "dos", "e", "em", "esse",
    "essa", "este", "esta", "explique", "me", "o", "os", "para", "por", "que", "um", "uma",
    "voce", "você", "sobre", "quero", "modo", "responda", "não", "nao", "entendi",
}
_WORD = re.compile(r"[\wÀ-ÿ]+", re.UNICODE)
_CITATION = re.compile(r"\[S(\d+)\]")


def tokenize(text: str) -> set[str]:
    return {word.lower() for word in _WORD.findall(text) if word.lower() not in STOPWORDS and len(word) > 2}


def _topic_records(topics_data: dict[str, Any]) -> list[dict[str, Any]]:
    topics = topics_data.get("topics", topics_data if isinstance(topics_data, list) else [])
    return topics if isinstance(topics, list) else []


def _matching_topic_ids(user_input: str, topics_data: dict[str, Any]) -> set[str]:
    q_tokens = tokenize(user_input)
    matches = set()
    for topic in _topic_records(topics_data):
        topic_text = " ".join(str(topic.get(key, "")) for key in ("topic_id", "name"))
        if q_tokens & tokenize(topic_text):
            matches.add(str(topic.get("topic_id", "")).lower())
    return matches


def plan_queries(user_input: str, topics_data: dict[str, Any]) -> list[str]:
    query = " ".join(user_input.split())
    queries: list[str] = []
    if query:
        queries.append(query)
    q_tokens = tokenize(query)
    best_topic = None
    best_overlap = 0
    for topic in _topic_records(topics_data):
        topic_text = " ".join(str(topic.get(key, "")) for key in ("topic_id", "name"))
        overlap = len(q_tokens & tokenize(topic_text))
        if overlap > best_overlap:
            best_overlap = overlap
            best_topic = topic
    if best_topic:
        topic_name = best_topic.get("name") or best_topic.get("topic_id")
        with_topic = f"{query} {topic_name}".strip()
        if with_topic and with_topic not in queries:
            queries.append(with_topic)
    keywords = " ".join(sorted(q_tokens)[:8])
    if keywords and keywords not in queries:
        queries.append(keywords)
    return queries[:3]


def dedupe_chunks(chunks: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[str] = set()
    deduped: list[dict[str, Any]] = []
    for chunk in chunks:
        chunk_id = str(chunk.get("chunk_id", ""))
        if not chunk_id or chunk_id in seen:
            continue
        seen.add(chunk_id)
        deduped.append(chunk)
    return deduped


def rerank_evidence(
    user_input: str,
    chunks: list[dict[str, Any]],
    topics_data: dict[str, Any] | None = None,
    *,
    limit: int = 3,
) -> list[dict[str, Any]]:
    q_tokens = tokenize(user_input)
    matching_topic_ids = _matching_topic_ids(user_input, topics_data or {})
    ranked: list[tuple[float, str, dict[str, Any]]] = []
    for chunk in chunks:
        text_tokens = tokenize(str(chunk.get("text", "")))
        overlap = len(q_tokens & text_tokens)
        overlap_score = overlap / max(len(q_tokens), 1)
        evaluator_score = float(chunk.get("evaluator_score") or chunk.get("score") or 0)
        chunk_topics = {str(topic).lower() for topic in chunk.get("topics", [])}
        topic_score = 0.45 if matching_topic_ids and chunk_topics & matching_topic_ids else 0.0
        final_score = overlap_score + (evaluator_score * 0.25) + topic_score
        enriched = dict(chunk)
        enriched["score_final"] = round(final_score, 6)
        enriched["lexical_overlap"] = overlap
        ranked.append((final_score, str(chunk.get("chunk_id", "")), enriched))
    ranked.sort(key=lambda item: (-item[0], item[1]))
    return [item[2] for item in ranked[:limit]]


def evidence_sufficient(evidence: list[dict[str, Any]]) -> bool:
    if not evidence:
        return False
    best = evidence[0]
    return int(best.get("lexical_overlap") or 0) > 0 or float(best.get("score_final") or 0) >= 0.35


def assign_source_ids(evidence: list[dict[str, Any]]) -> list[dict[str, Any]]:
    citations: list[dict[str, Any]] = []
    for index, chunk in enumerate(evidence, start=1):
        citation = dict(chunk)
        citation["source_id"] = f"S{index}"
        citations.append(citation)
    return citations


def validate_citation_ids(answer: str, citations: list[dict[str, Any]]) -> dict[str, Any]:
    available = {str(citation.get("source_id")) for citation in citations}
    used = {f"S{match}" for match in _CITATION.findall(answer)}
    invalid = sorted(used - available)
    return {"valid": not invalid, "used": sorted(used), "available": sorted(available), "invalid": invalid}


def strip_invalid_citations(answer: str, citations: list[dict[str, Any]]) -> str:
    available = {str(citation.get("source_id")) for citation in citations}

    def repl(match: re.Match[str]) -> str:
        source_id = f"S{match.group(1)}"
        return match.group(0) if source_id in available else ""

    return _CITATION.sub(repl, answer)


def citation_lines(citations: list[dict[str, Any]]) -> str:
    lines = []
    for citation in citations:
        topics = ", ".join(citation.get("topics") or [])
        lines.append(
            f"[{citation['source_id']}] {citation.get('source_url', 'fonte sem URL')} "
            f"(chunk_id={citation.get('chunk_id')}; tópicos={topics})"
        )
    return "\n".join(lines)


def first_sentence(text: str, max_chars: int = 240) -> str:
    sentence = re.split(r"(?<=[.!?])\s+", text.strip())[0] if text.strip() else ""
    return sentence[:max_chars].rstrip()
