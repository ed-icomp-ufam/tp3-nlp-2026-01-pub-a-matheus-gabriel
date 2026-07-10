from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
import sys

sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore


INTERNAL_TERMS = ("mcp", "chunk", "corpus", "get_chunk", "corpus_query")
SOURCE_RE = re.compile(r"\[S\d+\]")


CASES = [
    {
        "id": "objective_cycle_supported",
        "prompt": (
            "Modo ENADE: sobre ciclo hidrologico, assinale a correta: "
            "a) envolve evaporação, condensação, precipitação, infiltração e escoamento superficial "
            "b) é um instrumento musical usado em laboratório"
        ),
        "expected_skill": "tutor-simulado",
        "expected_alternative": "A",
    },
    {
        "id": "objective_basin_supported",
        "prompt": (
            "Assinale a correta sobre bacias hidrograficas: "
            "a) area de captacao natural da agua da precipitacao que converge para um unico ponto de saida "
            "b) medida da altura de chuva acumulada em milimetros"
        ),
        "expected_skill": "tutor-simulado",
        "expected_alternative": "A",
    },
    {
        "id": "objective_unsupported_options",
        "prompt": (
            "Modo ENADE sobre ciclo hidrologico: "
            "a) teoria musical aplicada "
            "b) romance medieval sem relacao com agua"
        ),
        "expected_skill": "tutor-simulado",
        "expected_alternative": "indeterminada",
    },
    {
        "id": "discursive_precipitation",
        "prompt": "Questao discursiva: responda em formato de prova o que é precipitacao.",
        "expected_skill": "tutor-simulado",
        "expected_prefix": "Resposta:",
    },
    {
        "id": "practice_not_simulado",
        "prompt": "quero praticar precipitacao com 1 pergunta",
        "expected_not_skill": "tutor-simulado",
    },
]


def main() -> int:
    parser = argparse.ArgumentParser(description="Run and check tutor-simulado quality cases.")
    parser.add_argument("--output", type=Path, default=ROOT / "evaluation" / "skill_iterations" / "tutor-simulado" / "manual" / "simulado_runs.jsonl")
    args = parser.parse_args()
    failures = asyncio.run(run_cases(args.output))
    print(json.dumps({"output": str(args.output), "failures": failures}, ensure_ascii=False, indent=2))
    return 1 if failures else 0


async def run_cases(output: Path) -> list[str]:
    output.parent.mkdir(parents=True, exist_ok=True)
    if output.exists():
        output.unlink()
    failures: list[str] = []
    previous_log_path = os.environ.get("TUTOR_LOG_PATH")
    os.environ["TUTOR_LOG_PATH"] = str(output.parent / "tutor_runs.jsonl")
    try:
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            loop = TutorLoop(
                user_id="aluno-simulado-quality",
                client=ContentMCPClient(),
                memory_store=MemoryStore(Path(tmp) / "memory.sqlite"),
            )
            await loop.setup()
            for case in CASES:
                answer = await loop.handle(case["prompt"])
                state = loop.last_state or {}
                record = {
                    "id": case["id"],
                    "prompt": case["prompt"],
                    "answer": answer,
                    "skill": state.get("skill"),
                    "intent": state.get("intent"),
                    "errors": state.get("errors", []),
                    "citations": [item.get("source_id") for item in state.get("citations", [])],
                    "tool_names": [call.get("tool") for call in state.get("tool_calls", [])],
                }
                output.write_text("", encoding="utf-8") if not output.exists() else None
                with output.open("a", encoding="utf-8") as handle:
                    handle.write(json.dumps(record, ensure_ascii=False) + "\n")
                failures.extend(check_case(case, record))
    finally:
        if previous_log_path is None:
            os.environ.pop("TUTOR_LOG_PATH", None)
        else:
            os.environ["TUTOR_LOG_PATH"] = previous_log_path
    return failures


def check_case(case: dict[str, Any], record: dict[str, Any]) -> list[str]:
    failures: list[str] = []
    answer = str(record["answer"])
    lowered = answer.lower()
    if expected := case.get("expected_skill"):
        if record.get("skill") != expected:
            failures.append(f"{case['id']}: skill={record.get('skill')!r}, esperado={expected!r}")
    if expected_not := case.get("expected_not_skill"):
        if record.get("skill") == expected_not:
            failures.append(f"{case['id']}: roteou indevidamente para {expected_not}")
        return failures
    for term in INTERNAL_TERMS:
        if term in lowered:
            failures.append(f"{case['id']}: termo interno exposto: {term}")
    if "Alternativa:" in answer:
        if "Justificativa curta:" not in answer or "Fontes:" not in answer:
            failures.append(f"{case['id']}: formato objetivo incompleto")
        alt = parse_alternative(answer)
        if alt != str(case.get("expected_alternative", "")).upper() and not (
            str(case.get("expected_alternative")) == "indeterminada" and alt == "INDETERMINADA"
        ):
            failures.append(f"{case['id']}: alternativa={alt!r}, esperado={case.get('expected_alternative')!r}")
        justification = section(answer, "Justificativa curta:", "Fontes:")
        if not SOURCE_RE.search(justification):
            failures.append(f"{case['id']}: justificativa sem citação inline")
    if prefix := case.get("expected_prefix"):
        if not answer.strip().startswith(prefix):
            failures.append(f"{case['id']}: resposta discursiva não começa com {prefix!r}")
        response = section(answer, "Resposta:", "Fontes:")
        if not SOURCE_RE.search(response):
            failures.append(f"{case['id']}: resposta discursiva sem citação inline")
    if not SOURCE_RE.search(answer) and "Não encontrei evidência suficiente" not in answer:
        failures.append(f"{case['id']}: resposta sem citação [Sx]")
    if any(title in answer for title in ("Resposta curta:", "Explicação:", "Pergunta:", "Dica:")):
        failures.append(f"{case['id']}: formato de outra skill apareceu na resposta")
    return failures


def parse_alternative(answer: str) -> str:
    match = re.search(r"^Alternativa:\s*(.+?)(?:\n|$)", answer.strip(), flags=re.IGNORECASE)
    return match.group(1).strip().upper() if match else ""


def section(answer: str, start_title: str, end_title: str) -> str:
    start = answer.find(start_title)
    if start == -1:
        return ""
    body_start = start + len(start_title)
    end = answer.find(end_title, body_start)
    return answer[body_start:end if end != -1 else len(answer)]


if __name__ == "__main__":
    raise SystemExit(main())
