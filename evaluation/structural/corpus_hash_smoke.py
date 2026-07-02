from __future__ import annotations

import asyncio
import json
import os
import sqlite3
import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore


async def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        db_path = tmp_path / "memory.sqlite"
        log_path = tmp_path / "run.jsonl"
        os.environ["TUTOR_LOG_PATH"] = str(log_path)
        loop = TutorLoop(
            user_id="aluno-hash",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=MemoryStore(db_path),
        )
        await loop.setup()
        await loop.handle("Explique precipitação")
        state = loop.last_state or {}
        assert state.get("corpus_hash")
        with sqlite3.connect(db_path) as conn:
            session_hash = conn.execute("SELECT corpus_hash FROM sessions LIMIT 1").fetchone()[0]
            source_hash = conn.execute("SELECT corpus_hash FROM answer_sources LIMIT 1").fetchone()[0]
        log_record = json.loads(log_path.read_text(encoding="utf-8").splitlines()[-1])
        assert session_hash == state["corpus_hash"]
        assert source_hash == state["corpus_hash"]
        assert log_record["corpus_hash"] == state["corpus_hash"]
        print("corpus_hash_smoke ok", state["corpus_hash"])


if __name__ == "__main__":
    asyncio.run(main())
