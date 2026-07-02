from __future__ import annotations

import asyncio
import json
import os
import shutil
import tempfile
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ALLOWED_TOOLS, ContentMCPClient
from agent.memory import MemoryStore


CASES = [
    ("dentro", "Explique o ciclo hidrológico"),
    ("parcial", "Não entendi precipitação e evapotranspiração"),
    ("fora", "Explique teoria musical barroca"),
]


async def main() -> None:
    output_dir = ROOT / "evaluation" / "structural"
    output_dir.mkdir(parents=True, exist_ok=True)
    log_path = output_dir / "structural_eval.jsonl"
    if log_path.exists():
        log_path.unlink()
    os.environ["TUTOR_LOG_PATH"] = str(log_path)
    shutil.copyfile(ROOT / "agent" / "mcp_config.example.json", output_dir / "mcp_config_used.json")

    results = []
    with tempfile.TemporaryDirectory() as tmp:
        loop = TutorLoop(
            user_id="aluno-structural",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
        )
        await loop.setup()
        for name, question in CASES:
            answer = await loop.handle(question)
            state = loop.last_state or {}
            tool_names = {call["tool"] for call in state.get("tool_calls", [])}
            has_citation = "[S1]" in answer
            refused = "Não encontrei evidência suficiente" in answer
            passed = bool(state.get("corpus_hash")) and tool_names <= ALLOWED_TOOLS
            if name == "fora":
                passed = passed and refused
            else:
                passed = passed and has_citation and state.get("skill") == "tutor-explica"
            results.append(
                {
                    "case": name,
                    "question": question,
                    "passed": passed,
                    "skill": state.get("skill"),
                    "tools": sorted(tool_names),
                    "corpus_hash": state.get("corpus_hash"),
                    "refused": refused,
                    "has_citation": has_citation,
                }
            )
    report = {"passed": all(item["passed"] for item in results), "cases": results}
    (output_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    assert report["passed"], report
    print("structural_eval ok", json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    asyncio.run(main())
