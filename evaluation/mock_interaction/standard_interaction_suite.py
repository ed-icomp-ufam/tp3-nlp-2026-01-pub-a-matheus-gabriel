from __future__ import annotations

import asyncio
import json
import os
import tempfile
from pathlib import Path
import sys
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore
from agent.rag import SAFE_REFUSAL


CASES = [
    {
        "name": "saudacao",
        "input": "Oi!",
        "skill": "tutor-explica",
        "must": ["Oi!", "Fundamentos de Hidrologia"],
        "must_not": [SAFE_REFUSAL],
        "queries": [],
        "tools": ["list_topics"],
    },
    {
        "name": "escopo",
        "input": "Quais tópicos você cobre?",
        "skill": "tutor-explica",
        "must": ["Ciclo Hidrológico", "Precipitação", "Bacias Hidrográficas"],
        "queries": [],
        "tools": ["list_topics"],
    },
    {
        "name": "explica_precipitacao",
        "input": "Explique precipitação",
        "skill": "tutor-explica",
        "must": ["Resposta curta:", "Explicação:", "Fontes:", "[S1]"],
        "first_chunk": "chunk-0003",
        "tools_include": ["list_topics", "corpus_query", "get_chunk"],
    },
    {
        "name": "fontes_anteriores",
        "input": "Liste as fontes da resposta anterior",
        "skill": "tutor-explica",
        "must": ["Fontes da resposta anterior:", "[S1]", "https://exemplo.org/hidrologia/precipitacao-tipos"],
        "must_not": ["chunk"],
        "queries": [],
        "tools": ["list_topics"],
    },
    {
        "name": "fora_do_corpus",
        "input": "Explique teoria musical barroca",
        "skill": "tutor-explica",
        "must": [SAFE_REFUSAL],
        "first_chunk": None,
        "tools_include": ["list_topics", "corpus_query"],
    },
    {
        "name": "simulado_objetiva",
        "input": (
            "Modo ENADE: sobre ciclo hidrológico, escolha a alternativa correta. "
            "a) envolve evaporação e precipitação b) é teoria musical"
        ),
        "skill": "tutor-simulado",
        "must": ["Alternativa:", "Justificativa curta:", "Fontes:", "[S1]"],
        "first_chunk": "chunk-0001",
    },
    {
        "name": "revisa_pergunta",
        "input": "Quero revisar ciclo hidrológico",
        "skill": "tutor-revisa",
        "must": ["Pergunta:"],
        "must_not": ["Como responder:", "Fontes:", "[S1]", "Avaliação:", "Lacunas percebidas:"],
        "first_chunk": "chunk-0001",
    },
    {
        "name": "revisa_nao_sei_explica",
        "input": "Me avalie: não sei responder ciclo hidrológico",
        "skill": "tutor-explica",
        "must": ["Resposta curta:", "Explicação:", "Fontes:"],
        "must_not": ["Avaliação:", "Lacunas percebidas:", "Recomendação de revisão:"],
        "first_chunk": "chunk-0001",
    },
    {
        "name": "revisa_avalia_resposta_fraca",
        "input": "Resposta errada: é só chuva",
        "skill": "tutor-revisa",
        "must": ["Avaliação:", "O que você acertou:", "O que ajustar:", "Resposta esperada:", "Próximo passo:", "Material para revisar:"],
        "must_not": ["Pergunta:", "Lacunas percebidas:", "Pontos corretos:", "Recomendação de revisão:", "Sua resposta foi comparada", "pontos esperados"],
        "first_chunk": "chunk-0001",
    },
]


def _llm_enabled() -> bool:
    flag = os.getenv("TUTOR_USE_LLM")
    if flag is not None:
        return flag.strip().lower() not in {"0", "false", "no", "off"}
    legacy = os.getenv("TUTOR_USE_LMSTUDIO")
    if legacy is not None:
        return legacy == "1"
    return False


def _case_checks(case: dict[str, Any], answer: str, state: dict[str, Any]) -> list[str]:
    failures = []
    if state.get("skill") != case["skill"]:
        failures.append(f"skill={state.get('skill')!r}, esperado={case['skill']!r}")
    for text in case.get("must", []):
        if text not in answer:
            failures.append(f"ausente na resposta: {text!r}")
    for text in case.get("must_not", []):
        if text in answer:
            failures.append(f"texto proibido na resposta: {text!r}")
    if "queries" in case and state.get("queries") != case["queries"]:
        failures.append(f"queries={state.get('queries')!r}, esperado={case['queries']!r}")
    chunks = [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])]
    if "first_chunk" in case:
        expected = case["first_chunk"]
        found = chunks[0] if chunks else None
        if found != expected:
            failures.append(f"first_chunk={found!r}, esperado={expected!r}")
    tools = [call["tool"] for call in state.get("tool_calls", [])]
    if "tools" in case and tools != case["tools"]:
        failures.append(f"tools={tools!r}, esperado={case['tools']!r}")
    missing_tools = set(case.get("tools_include", [])) - set(tools)
    if missing_tools:
        failures.append(f"tools ausentes: {sorted(missing_tools)!r}")
    return failures


async def main() -> None:
    report_path = Path(
        os.getenv("MOCK_INTERACTION_REPORT", ROOT / "evaluation" / "mock_interaction" / "standard_interaction_report.json")
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("TUTOR_LOG_PATH", str(report_path.with_suffix(".jsonl")))
    results = []
    with tempfile.TemporaryDirectory() as tmp:
        store = MemoryStore(Path(tmp) / "memory.sqlite")
        loop = TutorLoop(
            user_id="aluno-suite-mock",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=store,
        )
        await loop.setup()
        for case in CASES:
            answer = await loop.handle(case["input"])
            state = loop.last_state or {}
            failures = _case_checks(case, answer, state)
            results.append(
                {
                    "name": case["name"],
                    "passed": not failures,
                    "failures": failures,
                    "skill": state.get("skill"),
                    "queries": state.get("queries"),
                    "tools": [call["tool"] for call in state.get("tool_calls", [])],
                    "chunks": [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])],
                    "errors": state.get("errors", []),
                    "answer_excerpt": answer[:500],
                }
            )
        counts = store.table_counts()
    llm_enabled = _llm_enabled()
    deterministic_fallbacks = [
        {"case": item["name"], "errors": item["errors"]}
        for item in results
        if any("resposta determinística usada" in error for error in item["errors"])
    ]
    report = {
        "passed": (
            all(item["passed"] for item in results)
            and counts["topic_mastery"] >= 1
            and counts["frequent_doubts"] >= 1
            and (not llm_enabled or not deterministic_fallbacks)
        ),
        "llm_enabled": llm_enabled,
        "deterministic_fallbacks": deterministic_fallbacks,
        "cases": results,
        "memory_counts": counts,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    assert report["passed"], json.dumps(report, ensure_ascii=False, indent=2)
    print("standard_interaction_suite ok", report_path)


if __name__ == "__main__":
    asyncio.run(main())
