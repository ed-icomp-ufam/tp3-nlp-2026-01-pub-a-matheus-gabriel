"""SQLite-backed student memory for the tutor."""

from __future__ import annotations

import json
import sqlite3
import uuid
from pathlib import Path
from typing import Any


DEFAULT_DB_PATH = Path("data/memory/tutor_memory.sqlite")
SCHEMA_PATH = Path(__file__).with_name("memory_schema.sql")
MASTERY_LEVELS = {"unknown", "low", "medium", "high"}


def _json(data: Any) -> str:
    return json.dumps(data if data is not None else {}, ensure_ascii=False, sort_keys=True)


def _loads_json(value: Any, default: Any) -> Any:
    if isinstance(value, (dict, list)):
        return value
    if not isinstance(value, str) or not value.strip():
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


class MemoryStore:
    """Persistence layer for sessions, messages, mastery and answer sources."""

    def __init__(self, db_path: str | Path = DEFAULT_DB_PATH) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys = ON")
        return conn

    def _initialize(self) -> None:
        schema = SCHEMA_PATH.read_text(encoding="utf-8")
        with self._connect() as conn:
            conn.executescript(schema)

    def get_or_create_student(self, user_id: str) -> dict[str, Any]:
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO students (user_id)
                VALUES (?)
                ON CONFLICT(user_id) DO NOTHING
                """,
                (user_id,),
            )
            row = conn.execute("SELECT * FROM students WHERE user_id = ?", (user_id,)).fetchone()
        return dict(row)

    def start_session(
        self,
        user_id: str,
        *,
        active_server: str | None = None,
        discipline: str | None = None,
        corpus_hash: str | None = None,
    ) -> str:
        self.get_or_create_student(user_id)
        session_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions (session_id, user_id, active_server, discipline, corpus_hash)
                VALUES (?, ?, ?, ?, ?)
                """,
                (session_id, user_id, active_server, discipline, corpus_hash),
            )
        return session_id

    def update_session_context(
        self,
        session_id: str,
        *,
        active_server: str | None = None,
        discipline: str | None = None,
        corpus_hash: str | None = None,
    ) -> None:
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE sessions
                   SET active_server = COALESCE(?, active_server),
                       discipline = COALESCE(?, discipline),
                       corpus_hash = COALESCE(?, corpus_hash)
                 WHERE session_id = ?
                """,
                (active_server, discipline, corpus_hash, session_id),
            )

    def end_session(self, session_id: str) -> None:
        with self._connect() as conn:
            conn.execute(
                "UPDATE sessions SET ended_at = CURRENT_TIMESTAMP WHERE session_id = ?",
                (session_id,),
            )

    def save_message(
        self,
        session_id: str,
        *,
        role: str,
        content: str,
        skill: str | None = None,
        metadata: dict[str, Any] | None = None,
    ) -> str:
        message_id = str(uuid.uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO messages (message_id, session_id, role, skill, content, metadata_json)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (message_id, session_id, role, skill, content, _json(metadata)),
            )
        return message_id

    def get_recent_messages(self, user_id: str, limit: int = 8, session_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT m.*
                  FROM messages m
                  JOIN sessions s ON s.session_id = m.session_id
                 WHERE s.user_id = ?
                   AND (? IS NULL OR s.session_id = ?)
                 ORDER BY m.created_at DESC, m.rowid DESC
                 LIMIT ?
                """,
                (user_id, session_id, session_id, limit),
            ).fetchall()
        return [dict(row) for row in reversed(rows)]

    def get_last_answer_sources(self, user_id: str, session_id: str | None = None) -> list[dict[str, Any]]:
        with self._connect() as conn:
            answer = conn.execute(
                """
                SELECT m.message_id
                  FROM messages m
                  JOIN sessions s ON s.session_id = m.session_id
                 WHERE s.user_id = ?
                   AND (? IS NULL OR s.session_id = ?)
                   AND m.role = 'assistant'
                   AND EXISTS (
                       SELECT 1 FROM answer_sources a
                        WHERE a.answer_message_id = m.message_id
                   )
                 ORDER BY m.created_at DESC
                 LIMIT 1
                """,
                (user_id, session_id, session_id),
            ).fetchone()
            if answer is None:
                return []
            rows = conn.execute(
                """
                SELECT source_id, chunk_id, source_url, corpus_hash, evaluator_score, topic, metadata_json
                  FROM answer_sources
                 WHERE answer_message_id = ?
                 ORDER BY source_id
                """,
                (answer["message_id"],),
            ).fetchall()
        return [dict(row) for row in rows]

    def get_session_topics(self, user_id: str, session_id: str | None = None, limit: int = 8) -> list[dict[str, Any]]:
        """Return the unique sequence of content topics already answered in a session."""
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT m.message_id,
                       m.created_at,
                       m.metadata_json AS message_metadata_json,
                       a.topic AS source_topic,
                       a.metadata_json AS source_metadata_json
                  FROM messages m
                  JOIN sessions s ON s.session_id = m.session_id
                  LEFT JOIN answer_sources a ON a.answer_message_id = m.message_id
                 WHERE s.user_id = ?
                   AND (? IS NULL OR s.session_id = ?)
                   AND m.role = 'assistant'
                   AND EXISTS (
                       SELECT 1 FROM answer_sources ax
                        WHERE ax.answer_message_id = m.message_id
                   )
                 ORDER BY m.created_at ASC, m.rowid ASC, a.source_id ASC
                """,
                (user_id, session_id, session_id),
            ).fetchall()

        sequence: list[dict[str, Any]] = []
        seen: set[str] = set()
        current_message_id = ""
        message_topics: list[dict[str, Any]] = []

        def flush() -> None:
            for topic in message_topics:
                topic_id = str(topic.get("topic_id") or "").strip()
                if topic_id and topic_id not in seen:
                    seen.add(topic_id)
                    sequence.append(topic)
                    break

        for row in rows:
            data = dict(row)
            message_id = str(data.get("message_id") or "")
            if message_id != current_message_id:
                if current_message_id:
                    flush()
                current_message_id = message_id
                message_topics = []
                metadata = _loads_json(data.get("message_metadata_json"), {})
                topic_context = metadata.get("topic_context") if isinstance(metadata, dict) else {}
                if isinstance(topic_context, dict) and topic_context.get("topic_id"):
                    message_topics.append(
                        {
                            "topic_id": str(topic_context.get("topic_id") or ""),
                            "topic_name": str(topic_context.get("topic_name") or topic_context.get("topic_id") or ""),
                            "message_id": message_id,
                            "created_at": data.get("created_at"),
                            "source": "message_metadata",
                        }
                    )

            source_metadata = _loads_json(data.get("source_metadata_json"), {})
            source_topics = source_metadata.get("topics") if isinstance(source_metadata, dict) else []
            if not source_topics and data.get("source_topic"):
                source_topics = [part.strip() for part in str(data["source_topic"]).split(",") if part.strip()]
            for source_topic in source_topics or []:
                topic_id = str(source_topic).strip()
                if topic_id:
                    message_topics.append(
                        {
                            "topic_id": topic_id,
                            "topic_name": topic_id,
                            "message_id": message_id,
                            "created_at": data.get("created_at"),
                            "source": "answer_sources",
                        }
                    )
        if current_message_id:
            flush()
        return sequence[:limit]

    def get_pending_review(self, session_id: str | None) -> dict[str, Any] | None:
        if not session_id:
            return None
        with self._connect() as conn:
            row = conn.execute(
                """
                SELECT *
                  FROM review_state
                 WHERE session_id = ?
                   AND status = 'pending'
                 LIMIT 1
                """,
                (session_id,),
            ).fetchone()
        if row is None:
            return None
        data = dict(row)
        try:
            payload = json.loads(data.pop("evidence_json") or "[]")
        except json.JSONDecodeError:
            payload = []
        if isinstance(payload, dict):
            data["evidence"] = payload.get("evidence", [])
            data["expected_points"] = payload.get("expected_points", [])
        else:
            data["evidence"] = payload
            data["expected_points"] = []
        return data

    def save_pending_review(
        self,
        session_id: str,
        user_id: str,
        *,
        topic: str,
        question: str,
        evidence: list[dict[str, Any]],
        expected_points: list[str] | None = None,
    ) -> None:
        self.get_or_create_student(user_id)
        payload = {"evidence": evidence, "expected_points": expected_points or []}
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO review_state (session_id, user_id, topic, question, evidence_json, status)
                VALUES (?, ?, ?, ?, ?, 'pending')
                ON CONFLICT(session_id) DO UPDATE SET
                    topic = excluded.topic,
                    question = excluded.question,
                    evidence_json = excluded.evidence_json,
                    status = 'pending',
                    updated_at = CURRENT_TIMESTAMP
                """,
                (session_id, user_id, topic, question, _json(payload)),
            )

    def complete_review(self, session_id: str | None) -> None:
        self._set_review_status(session_id, "completed")

    def cancel_review(self, session_id: str | None) -> None:
        self._set_review_status(session_id, "cancelled")

    def _set_review_status(self, session_id: str | None, status: str) -> None:
        if not session_id:
            return
        with self._connect() as conn:
            conn.execute(
                """
                UPDATE review_state
                   SET status = ?,
                       updated_at = CURRENT_TIMESTAMP
                 WHERE session_id = ?
                   AND status = 'pending'
                """,
                (status, session_id),
            )

    def update_topic_mastery(
        self,
        user_id: str,
        *,
        discipline: str | None,
        topic: str,
        mastery_level: str,
        evidence: str | None = None,
    ) -> None:
        if mastery_level not in MASTERY_LEVELS:
            raise ValueError(f"mastery_level inválido: {mastery_level}")
        self.get_or_create_student(user_id)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO topic_mastery (user_id, discipline, topic, mastery_level, evidence)
                VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(user_id, discipline, topic) DO UPDATE SET
                    mastery_level = excluded.mastery_level,
                    evidence = excluded.evidence,
                    updated_at = CURRENT_TIMESTAMP
                """,
                (user_id, discipline or "", topic, mastery_level, evidence),
            )

    def register_frequent_doubt(
        self,
        user_id: str,
        *,
        discipline: str | None,
        topic: str,
        doubt_summary: str,
    ) -> None:
        self.get_or_create_student(user_id)
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO frequent_doubts (user_id, discipline, topic, doubt_summary, count)
                VALUES (?, ?, ?, ?, 1)
                ON CONFLICT(user_id, discipline, topic, doubt_summary) DO UPDATE SET
                    count = count + 1,
                    last_seen_at = CURRENT_TIMESTAMP
                """,
                (user_id, discipline or "", topic, doubt_summary),
            )

    def save_answer_sources(self, answer_message_id: str, citations: list[dict[str, Any]]) -> None:
        with self._connect() as conn:
            for citation in citations:
                topics = citation.get("topics") or []
                topic = ", ".join(topics) if isinstance(topics, list) else str(topics)
                conn.execute(
                    """
                    INSERT INTO answer_sources (
                        answer_source_id, answer_message_id, source_id, chunk_id, source_url,
                        corpus_hash, evaluator_score, topic, metadata_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(uuid.uuid4()),
                        answer_message_id,
                        citation.get("source_id"),
                        citation.get("chunk_id"),
                        citation.get("source_url"),
                        citation.get("corpus_hash"),
                        citation.get("evaluator_score"),
                        topic,
                        _json(citation),
                    ),
                )

    def get_prompt_context(
        self,
        user_id: str,
        *,
        session_id: str | None = None,
        discipline: str | None = None,
        topics: list[str] | None = None,
    ) -> dict[str, Any]:
        self.get_or_create_student(user_id)
        discipline_key = discipline or ""
        topic_filter = topics or []
        with self._connect() as conn:
            mastery_rows = conn.execute(
                """
                SELECT topic, mastery_level, evidence, updated_at
                  FROM topic_mastery
                 WHERE user_id = ?
                   AND (? = '' OR discipline = ?)
                 ORDER BY updated_at DESC
                 LIMIT 12
                """,
                (user_id, discipline_key, discipline_key),
            ).fetchall()
            doubt_rows = conn.execute(
                """
                SELECT topic, doubt_summary, count, last_seen_at
                  FROM frequent_doubts
                 WHERE user_id = ?
                   AND (? = '' OR discipline = ?)
                 ORDER BY count DESC, last_seen_at DESC
                 LIMIT 8
                """,
                (user_id, discipline_key, discipline_key),
            ).fetchall()
        mastery = [dict(row) for row in mastery_rows]
        doubts = [dict(row) for row in doubt_rows]
        if topic_filter:
            wanted = set(topic_filter)
            mastery = [row for row in mastery if row["topic"] in wanted or not wanted]
            doubts = [row for row in doubts if row["topic"] in wanted or not wanted]
        return {
            "user_id": user_id,
            "topic_mastery": mastery,
            "frequent_doubts": doubts,
            "recent_messages": self.get_recent_messages(user_id, limit=6, session_id=session_id),
            "pending_review": self.get_pending_review(session_id),
            "memory_used": bool(mastery or doubts),
        }

    def table_counts(self) -> dict[str, int]:
        tables = ["students", "sessions", "messages", "topic_mastery", "frequent_doubts", "answer_sources", "review_state"]
        with self._connect() as conn:
            return {table: conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0] for table in tables}
