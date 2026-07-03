from __future__ import annotations

import asyncio
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from agent.loop import TutorLoop
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore
from agent.rag import SAFE_REFUSAL, validate_citation_ids


SCENARIOS: list[dict[str, Any]] = [
    {
        "name": "inicio_revisao_sem_avaliacao_prematura",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_review_action": "none",
                "topic": "ciclo-hidrologico",
                "pending_topic": "ciclo-hidrologico",
                "must": ["Pergunta:"],
                "must_not": ["Como responder:", "Fontes:", "[S1]", "Avaliação:", "Lacunas percebidas:", "Recomendação de revisão:"],
                "allow_no_sources": True,
            }
        ],
    },
    {
        "name": "resposta_parcial_conclui_revisao_com_cobranca_de_profundidade",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "ciclo-hidrologico",
                "must": ["Pergunta:"],
                "must_not": ["Como responder:", "Fontes:", "[S1]", "Avaliação:", "Lacunas percebidas:"],
                "allow_no_sources": True,
            },
            {
                "input": "O ciclo hidrológico é o movimento contínuo da água, com evaporação, condensação, precipitação, infiltração e escoamento.",
                "skill": "tutor-revisa",
                "intent": "review_answer",
                "pending_review_action": "answer",
                "pending_topic": None,
                "must": [
                    "Avaliação:",
                    "O que você acertou:",
                    "O que ajustar:",
                    "energia solar",
                    "gravidade",
                    "Resposta esperada:",
                    "Próximo passo:",
                    "Material para revisar:",
                ],
                "must_not": [
                    "Ainda não avaliei",
                    "Lacunas percebidas:",
                    "Pontos corretos:",
                    "O que faltou:",
                    "Recomendação de revisão:",
                    "Sua resposta foi comparada",
                    "pontos esperados",
                    "não mencionou",
                    "evapotranspiração",
                ],
            },
        ],
    },
    {
        "name": "resposta_incompleta_conclui_revisao",
        "turns": [
            {
                "input": "Quero revisar bacia hidrográfica",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "bacias-hidrograficas",
                "must": ["Pergunta:"],
                "must_not": ["Como responder:", "Fontes:", "[S1]", "Avaliação:", "Lacunas percebidas:"],
                "allow_no_sources": True,
            },
            {
                "input": "Não sei explicar direito.",
                "skill": "tutor-explica",
                "intent": "review_clarification",
                "pending_review_action": "clarification",
                "pending_topic": "bacias-hidrograficas",
                "must": [
                    "Resposta curta:",
                    "Explicação:",
                    "Fontes:",
                ],
                "must_not": ["Avaliação:", "Lacunas percebidas:", "Recomendação de revisão:"],
            },
        ],
    },
    {
        "name": "dica_mantem_revisao_pendente",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "ciclo-hidrologico",
                "allow_no_sources": True,
            },
            {
                "input": "me dá uma dica",
                "skill": "tutor-revisa",
                "intent": "review_hint",
                "pending_review_action": "hint",
                "pending_topic": "ciclo-hidrologico",
                "must": ["Dica:"],
                "must_not": [
                    "Resposta curta:",
                    "Avaliação:",
                    "Fontes:",
                    "Material para revisar:",
                    "[S1]",
                    "Pense nos termos centrais",
                    "Explique, com suas palavras",
                ],
                "allow_no_sources": True,
            },
        ],
    },
    {
        "name": "esclarecimento_mantem_revisao_pendente",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "ciclo-hidrologico",
                "allow_no_sources": True,
            },
            {
                "input": "me relembra o que é hidrológico?",
                "skill": "tutor-explica",
                "pending_review_action": "clarification",
                "pending_topic": "ciclo-hidrologico",
                "must": ["Resposta curta:", "Fontes:"],
                "must_not": ["Avaliação:", "Lacunas percebidas:"],
            },
        ],
    },
    {
        "name": "novo_assunto_mantem_revisao_pendente",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "ciclo-hidrologico",
                "allow_no_sources": True,
            },
            {
                "input": "O que é precipitação?",
                "skill": "tutor-explica",
                "pending_review_action": "new_request",
                "topic": "precipitacao",
                "pending_topic": "ciclo-hidrologico",
                "must": ["Resposta curta:", "Fontes:"],
                "must_not": ["Avaliação:", "Lacunas percebidas:"],
            },
        ],
    },
    {
        "name": "cancelamento_remove_revisao_pendente",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "ciclo-hidrologico",
                "allow_no_sources": True,
            },
            {
                "input": "cancela revisão",
                "pending_review_action": "cancel",
                "pending_topic": None,
                "must": ["cancelada"],
                "allow_no_sources": True,
            },
        ],
    },
    {
        "name": "nova_revisao_substitui_pendencia",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "ciclo-hidrologico",
                "allow_no_sources": True,
            },
            {
                "input": "quero revisar precipitação",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_review_action": "new_request",
                "topic": "precipitacao",
                "pending_topic": "precipitacao",
                "must": ["Pergunta:"],
                "must_not": ["Como responder:", "Fontes:", "[S1]", "Avaliação:", "Lacunas percebidas:"],
                "allow_no_sources": True,
            },
        ],
    },
    {
        "name": "pedido_revisao_com_typo_resolve_topico",
        "turns": [
            {
                "input": "gostaria de revisar o conceito de preciptação",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "topic": "precipitacao",
                "pending_topic": "precipitacao",
                "must": ["Pergunta:"],
                "must_not": ["Como responder:", "Fontes:", "[S1]", "Avaliação:", "Lacunas percebidas:"],
                "allow_no_sources": True,
            }
        ],
    },
    {
        "name": "avaliacao_direta_sem_pendencia",
        "turns": [
            {
                "input": "Me avalie: não sei responder ciclo hidrológico",
                "skill": "tutor-explica",
                "intent": "explain",
                "pending_topic": None,
                "must": ["Resposta curta:", "Explicação:", "Fontes:"],
                "must_not": ["Avaliação:", "Lacunas percebidas:", "Recomendação de revisão:"],
            }
        ],
    },
    {
        "name": "simulado_nao_consome_revisao_pendente",
        "turns": [
            {
                "input": "Quero revisar ciclo hidrológico",
                "skill": "tutor-revisa",
                "intent": "start_review",
                "pending_topic": "ciclo-hidrologico",
                "allow_no_sources": True,
            },
            {
                "input": "Modo ENADE: sobre ciclo hidrológico, escolha a alternativa correta. a) envolve evaporação e precipitação b) é teoria musical",
                "skill": "tutor-simulado",
                "intent": "simulado",
                "pending_review_action": "new_request",
                "pending_topic": "ciclo-hidrologico",
                "must": ["Alternativa:", "Fontes:"],
                "must_not": ["evaporação é parte da etapa de escoamento superficial"],
            },
        ],
    },
]

GLOBAL_FORBIDDEN = [
    "Peça ao aluno",
    "O aluno deve",
    "A resposta do aluno",
    "Recomendação de revisição",
    "MCP",
    "chunk",
    "corpus",
    "corpus_query",
    "get_chunk",
]


async def main() -> None:
    os.environ.setdefault("TUTOR_USE_LLM", "1")
    os.environ.setdefault("LLM_PROVIDER", "lmstudio")
    os.environ.setdefault("LMSTUDIO_BASE_URL", "http://localhost:1234/v1")
    os.environ.setdefault("LMSTUDIO_API_KEY", "lm-studio")
    os.environ.setdefault("LMSTUDIO_MODEL", "qwen2.5-7b-instruct-mlx")
    report_path = Path(
        os.getenv(
            "REVISA_FLOW_REPORT",
            ROOT / "evaluation" / "mock_interaction" / "revisa_flow_report.json",
        )
    )
    markdown_path = Path(
        os.getenv(
            "REVISA_FLOW_MARKDOWN_REPORT",
            ROOT / "docs" / "reports" / "revisa_flow_lmstudio_report.md",
        )
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    os.environ.setdefault("TUTOR_LOG_PATH", str(report_path.with_suffix(".jsonl")))

    scenario_results = []
    for scenario in SCENARIOS:
        scenario_results.append(await _run_scenario(scenario))

    report = {
        "passed": all(result["passed"] for result in scenario_results),
        "llm_enabled": _llm_enabled(),
        "provider": os.getenv("LLM_PROVIDER", ""),
        "model": os.getenv("LMSTUDIO_MODEL") or os.getenv("NVIDIA_MODEL") or "",
        "scenarios": scenario_results,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(_to_markdown(report), encoding="utf-8")
    assert report["passed"], json.dumps(report, ensure_ascii=False, indent=2)
    print("revisa_flow_suite ok", report_path, markdown_path)


async def _run_scenario(scenario: dict[str, Any]) -> dict[str, Any]:
    turns = []
    with tempfile.TemporaryDirectory() as tmp:
        store = MemoryStore(Path(tmp) / "memory.sqlite")
        loop = TutorLoop(
            user_id=f"aluno-{scenario['name']}",
            client=ContentMCPClient("agent/mcp_config.example.json"),
            memory_store=store,
        )
        await loop.setup()
        for index, turn in enumerate(scenario["turns"], start=1):
            answer = await loop.handle(turn["input"])
            state = loop.last_state or {}
            pending = store.get_pending_review(loop.session_id)
            failures = _check_turn(turn, answer, state, pending)
            turns.append(
                {
                    "index": index,
                    "input": turn["input"],
                    "answer": answer,
                    "skill": state.get("skill"),
                    "intent": state.get("intent"),
                    "intent_source": state.get("intent_source"),
                    "pending_review_action": state.get("pending_review_action"),
                    "topic_context": state.get("topic_context"),
                    "queries": state.get("queries"),
                    "chunks": [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])],
                    "citations": [citation.get("source_id") for citation in state.get("citations", [])],
                    "pending_review": pending,
                    "errors": state.get("errors", []),
                    "failures": failures,
                    "passed": not failures,
                }
            )
    return {
        "name": scenario["name"],
        "passed": all(turn["passed"] for turn in turns),
        "turns": turns,
    }


def _check_turn(
    expected: dict[str, Any],
    answer: str,
    state: dict[str, Any],
    pending: dict[str, Any] | None,
) -> list[str]:
    failures: list[str] = []
    for key in ("skill", "intent", "pending_review_action"):
        if key in expected and state.get(key) != expected[key]:
            failures.append(f"{key}={state.get(key)!r}, esperado={expected[key]!r}")

    topic = expected.get("topic")
    if topic and state.get("topic_context", {}).get("topic_id") != topic:
        failures.append(f"topic={state.get('topic_context', {}).get('topic_id')!r}, esperado={topic!r}")

    if "pending_topic" in expected:
        expected_topic = expected["pending_topic"]
        found_topic = pending.get("topic") if pending else None
        if found_topic != expected_topic:
            failures.append(f"pending_topic={found_topic!r}, esperado={expected_topic!r}")

    for text in expected.get("must", []):
        if text not in answer:
            failures.append(f"ausente na resposta: {text!r}")
    for text in [*GLOBAL_FORBIDDEN, *expected.get("must_not", [])]:
        if text.casefold() in answer.casefold():
            failures.append(f"texto proibido na resposta: {text!r}")

    if answer == SAFE_REFUSAL:
        failures.append("resposta caiu na recusa segura")

    citations = state.get("citations", [])
    if not expected.get("allow_no_sources") and citations:
        result = validate_citation_ids(answer, citations)
        if result["invalid"]:
            failures.append(f"citacoes invalidas: {result['invalid']!r}")
        if not result["used"]:
            failures.append("nenhuma fonte MCP citada")

    return failures


def _llm_enabled() -> bool:
    flag = os.getenv("TUTOR_USE_LLM")
    if flag is not None:
        return flag.strip().lower() not in {"0", "false", "no", "off"}
    return True


def _to_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Testes do Fluxo tutor-revisa",
        "",
        f"Resultado geral: {'passou' if report['passed'] else 'falhou'}.",
        f"LLM ativo: {report['llm_enabled']}.",
        f"Provider: {report.get('provider') or 'não informado'}.",
        f"Modelo: {report.get('model') or 'não informado'}.",
        "",
        "## Resumo",
        "",
        "| Cenário | Turnos | Resultado |",
        "| --- | ---: | --- |",
    ]
    for scenario in report["scenarios"]:
        lines.append(
            f"| {scenario['name']} | {len(scenario['turns'])} | "
            f"{'passou' if scenario['passed'] else 'falhou'} |"
        )
    for scenario in report["scenarios"]:
        lines.extend(["", f"## {scenario['name']}", ""])
        for turn in scenario["turns"]:
            pending = turn.get("pending_review")
            topic_context = turn.get("topic_context") or {}
            lines.extend(
                [
                    f"### Turno {turn['index']}",
                    "",
                    "Entrada:",
                    "",
                    "```text",
                    turn["input"],
                    "```",
                    "",
                    (
                        f"Skill: `{turn.get('skill')}` | Intent: `{turn.get('intent')}` | "
                        f"Ação revisão: `{turn.get('pending_review_action')}`"
                    ),
                    "",
                    (
                        "Tópico resolvido: "
                        f"`{topic_context.get('topic_id') or ''}` / `{topic_context.get('topic_name') or ''}`"
                    ),
                    "",
                    "Revisão pendente após o turno:",
                    "",
                    "```json",
                    json.dumps(_compact_pending(pending), ensure_ascii=False, indent=2) if pending else "null",
                    "```",
                    "",
                    "Chunks usados:",
                    "",
                    "```text",
                    ", ".join(turn.get("chunks") or []) or "nenhum",
                    "```",
                    "",
                    "Resposta:",
                    "",
                    "```text",
                    turn["answer"],
                    "```",
                    "",
                    "Resultado do turno:",
                    "",
                    "```text",
                    "passou" if turn["passed"] else "\n".join(turn["failures"]),
                    "```",
                ]
            )
    return "\n".join(lines) + "\n"


def _compact_pending(pending: dict[str, Any]) -> dict[str, Any]:
    return {
        "topic": pending.get("topic"),
        "question": pending.get("question"),
        "expected_points": pending.get("expected_points", []),
        "status": pending.get("status"),
        "evidence_chunks": [item.get("chunk_id") for item in pending.get("evidence", [])],
    }


if __name__ == "__main__":
    asyncio.run(main())
