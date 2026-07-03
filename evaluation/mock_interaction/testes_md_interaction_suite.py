from __future__ import annotations

import asyncio
import json
import os
import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore
from agent.rag import SAFE_REFUSAL


INPUTS = [
    "O que é baxia hidrográfica?",
    "O que é precepitação?",
    "A água fica rodando como?",
    "Como funciona esse negócio da chuva?",
    "quero revisar bacia hidrográfica",
    "gostaria de revisar o conceito de preciptação",
]


async def main() -> None:
    os.environ.setdefault("TUTOR_USE_LLM", "1")
    os.environ.setdefault("LLM_PROVIDER", "lmstudio")
    os.environ.setdefault("LMSTUDIO_BASE_URL", "http://localhost:1234/v1")
    os.environ.setdefault("LMSTUDIO_API_KEY", "lm-studio")
    os.environ.setdefault("LMSTUDIO_MODEL", "qwen2.5-7b-instruct-mlx")
    report_path = Path(
        os.getenv(
            "TESTES_MD_REPORT",
            ROOT / "evaluation" / "mock_interaction" / "testes_md_lmstudio_report.json",
        )
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("TUTOR_LOG_PATH", str(report_path.with_suffix(".jsonl")))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        loop = TutorLoop(
            user_id="aluno-testes-md",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
        )
        await loop.setup()
        for text in INPUTS:
            answer = await loop.handle(text)
            state = loop.last_state or {}
            results.append(
                {
                    "input": text,
                    "answer": answer,
                    "skill": state.get("skill"),
                    "intent": state.get("intent"),
                    "intent_source": state.get("intent_source"),
                    "pending_review_action": state.get("pending_review_action"),
                    "queries": state.get("queries"),
                    "topic_context": state.get("topic_context"),
                    "chunks": [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])],
                    "errors": state.get("errors", []),
                    "passed": SAFE_REFUSAL not in answer and "Limite da resposta:" not in answer,
                }
            )
    report = {"passed": all(item["passed"] for item in results), "cases": results}
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    assert report["passed"], json.dumps(report, ensure_ascii=False, indent=2)
    print("testes_md_interaction_suite ok", report_path)


if __name__ == "__main__":
    asyncio.run(main())
