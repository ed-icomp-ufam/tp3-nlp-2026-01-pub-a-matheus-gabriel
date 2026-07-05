from __future__ import annotations

import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.memory import MemoryStore


def main() -> None:
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        store = MemoryStore(Path(tmp) / "memory.sqlite")
        session_id = store.start_session(
            "aluno-smoke",
            active_server="conteudo-fase1-mock",
            discipline="Fundamentos de Hidrologia",
            corpus_hash="hash-smoke",
        )
        user_msg = store.save_message(session_id, role="user", skill="tutor-explica", content="Explique precipitação")
        answer_msg = store.save_message(session_id, role="assistant", skill="tutor-explica", content="Resposta citada [S1]")
        store.update_topic_mastery(
            "aluno-smoke",
            discipline="Fundamentos de Hidrologia",
            topic="precipitacao",
            mastery_level="low",
            evidence=user_msg,
        )
        store.register_frequent_doubt(
            "aluno-smoke",
            discipline="Fundamentos de Hidrologia",
            topic="precipitacao",
            doubt_summary="confunde tipos de precipitação",
        )
        store.save_answer_sources(
            answer_msg,
            [
                {
                    "source_id": "S1",
                    "chunk_id": "chunk-0003",
                    "source_url": "https://exemplo.org/hidrologia/precipitacao-tipos",
                    "topics": ["precipitacao"],
                    "evaluator_score": 0.88,
                    "corpus_hash": "hash-smoke",
                }
            ],
        )
        history = store.get_recent_messages("aluno-smoke")
        counts = store.table_counts()
        assert len(history) == 2
        assert counts["students"] == 1
        assert counts["sessions"] == 1
        assert counts["messages"] == 2
        assert counts["topic_mastery"] == 1
        assert counts["frequent_doubts"] == 1
        assert counts["answer_sources"] == 1
        print("memory_smoke ok", counts)


if __name__ == "__main__":
    main()
