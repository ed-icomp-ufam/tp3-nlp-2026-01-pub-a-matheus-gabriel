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


USER_ID = "aluno-observacao-longa"

SESSIONS = [
    {
        "name": "sessao_1_revisao_ciclo_com_duvidas",
        "goal": "Entrar em revisão, pedir dica, pedir esclarecimento, errar, repetir e trocar de tópico.",
        "turns": [
            "Quero revisar ciclo hidrológico",
            "me dá uma dica",
            "não entendi o que é evaporação nesse ciclo",
            "vou tentar: é quando a água sobe e depois cai, só isso",
            "quero revisar ciclo hidrológico de novo",
            "dá uma pista sem responder",
            "é a circulação de água entre atmosfera, superfície e solo com evaporação, condensação, precipitação e escoamento",
            "agora me explique evapotranspiração",
            "quero revisar precipitação",
            "qual a diferença entre chuva e precipitação?",
            "resposta: precipitação é quando a água cai da atmosfera por gravidade e pode ser convectiva, orográfica ou frontal",
            "liste as fontes da resposta anterior",
        ],
    },
    {
        "name": "sessao_2_memoria_e_bacia",
        "goal": "Abrir nova sessão com o mesmo aluno e observar se a memória aparece em explicações e revisão.",
        "turns": [
            "Oi",
            "Explique ciclo hidrológico de novo, mas bem simples",
            "quero revisar bacia hidrográfica",
            "me ajuda sem responder",
            "é tipo um rio grande",
            "não sei direito, me explica bacia hidrográfica",
            "quero revisar bacia hidrográfica de novo",
            "bacia hidrográfica é a área que capta água da precipitação e leva o escoamento para um exutório",
            "o que eu deveria estudar agora?",
        ],
    },
    {
        "name": "sessao_3_typos_simulado_e_limites",
        "goal": "Forçar erros de digitação, simulado durante revisão pendente, resposta tardia e pedido fora do escopo.",
        "turns": [
            "qro reivsar precepitação",
            "me da dica",
            "não lembro",
            "quer dizer que preciptação é chuva medida em milimetros?",
            "Modo ENADE: sobre precipitação, escolha a alternativa correta. a) ocorre quando vapor condensado cai pela gravidade b) é teoria musical",
            "a resposta da revisão é: ocorre quando o vapor condensado cai e pode ser convectiva, orográfica e frontal",
            "quero revisar teoria musical",
            "cancela revisão",
            "Quais fontes você usou na última resposta?",
        ],
    },
]


async def main() -> None:
    os.environ.setdefault("TUTOR_USE_LLM", "1")
    os.environ.setdefault("TUTOR_USE_INTENT_LLM", "1")
    os.environ.setdefault("LLM_PROVIDER", "lmstudio")
    os.environ.setdefault("LMSTUDIO_BASE_URL", "http://localhost:1234/v1")
    os.environ.setdefault("LMSTUDIO_API_KEY", "lm-studio")
    os.environ.setdefault("LMSTUDIO_MODEL", "qwen2.5-7b-instruct-mlx")

    report_path = Path(
        os.getenv(
            "LONG_REVISA_REPORT",
            ROOT / "evaluation" / "mock_interaction" / "long_revisa_observation_report.json",
        )
    )
    markdown_path = Path(
        os.getenv(
            "LONG_REVISA_MARKDOWN_REPORT",
            ROOT / "docs" / "reports" / "long_revisa_observation_report.md",
        )
    )
    report_path.parent.mkdir(parents=True, exist_ok=True)
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    os.environ["TUTOR_LOG_PATH"] = str(report_path.with_suffix(".jsonl"))

    with tempfile.TemporaryDirectory() as tmp:
        store = MemoryStore(Path(tmp) / "memory.sqlite")
        session_results = []
        for session in SESSIONS:
            session_results.append(await _run_session(store, session))
        final_memory = store.get_prompt_context(USER_ID, discipline="Fundamentos de Hidrologia")
        final_counts = store.table_counts()

    report = {
        "llm_enabled": _llm_enabled(),
        "provider": os.getenv("LLM_PROVIDER", ""),
        "model": os.getenv("LMSTUDIO_MODEL") or os.getenv("NVIDIA_MODEL") or "",
        "user_id": USER_ID,
        "sessions": session_results,
        "final_memory": _compact_memory(final_memory),
        "final_counts": final_counts,
    }
    report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(_to_markdown(report), encoding="utf-8")
    print("long_revisa_observation ok", report_path, markdown_path)


async def _run_session(store: MemoryStore, session: dict[str, Any]) -> dict[str, Any]:
    loop = TutorLoop(
        user_id=USER_ID,
        client=ContentMCPClient("agent/mcp_config.example.json"),
        memory_store=store,
    )
    await loop.setup()
    turns = []
    for index, text in enumerate(session["turns"], start=1):
        answer = await loop.handle(text)
        state = loop.last_state or {}
        pending = store.get_pending_review(loop.session_id)
        memory_context = store.get_prompt_context(
            USER_ID,
            session_id=loop.session_id,
            discipline=state.get("discipline"),
        )
        turns.append(
            {
                "index": index,
                "input": text,
                "answer": answer,
                "skill": state.get("skill"),
                "intent": state.get("intent"),
                "intent_source": state.get("intent_source"),
                "pending_review_action": state.get("pending_review_action"),
                "topic_context": state.get("topic_context"),
                "queries": state.get("queries"),
                "chunks": [chunk.get("chunk_id") for chunk in state.get("selected_evidence", [])],
                "citations": [citation.get("source_id") for citation in state.get("citations", [])],
                "memory_signals_used": state.get("memory_signals_used", []),
                "errors": state.get("errors", []),
                "pending_review": pending,
                "memory_after_turn": _compact_memory(memory_context),
                "automatic_notes": _automatic_notes(text, answer, state, pending),
            }
        )
    return {
        "name": session["name"],
        "goal": session["goal"],
        "session_id": loop.session_id,
        "turns": turns,
    }


def _automatic_notes(
    user_input: str,
    answer: str,
    state: dict[str, Any],
    pending: dict[str, Any] | None,
) -> list[str]:
    notes = []
    lowered_answer = answer.casefold()
    if state.get("pending_review_action") == "hint":
        if "pense nos termos centrais" in lowered_answer:
            notes.append("Dica aparenta ser genérica e reaproveita a pergunta pendente.")
        if "[s" in lowered_answer or "fontes:" in lowered_answer:
            notes.append("Dica vazou fonte, o que não deveria ocorrer.")
    if state.get("intent") == "start_review":
        if "explique, com suas palavras, o conceito" in lowered_answer or "qual é a definição" in lowered_answer:
            notes.append("Pergunta de revisão é válida, mas pouco variada.")
        if "fontes:" in lowered_answer or "como responder:" in lowered_answer:
            notes.append("Pergunta inicial trouxe orientação/fonte, contra o contrato atual.")
    if any(term in lowered_answer for term in ("mcp", "chunk", "corpus", "limite da resposta")):
        notes.append("Resposta expôs detalhe interno ou seção técnica.")
    if "não encontrei evidência suficiente" in lowered_answer:
        notes.append("Resposta caiu em recusa segura.")
    if state.get("errors"):
        notes.append("Turno teve normalização/fallback: " + "; ".join(state["errors"]))
    if pending:
        notes.append(f"Revisão pendente: {pending.get('topic')}")
    return notes


def _compact_memory(memory: dict[str, Any]) -> dict[str, Any]:
    return {
        "memory_used": memory.get("memory_used", False),
        "topic_mastery": memory.get("topic_mastery", []),
        "frequent_doubts": memory.get("frequent_doubts", []),
        "pending_review": _compact_pending(memory.get("pending_review")),
        "recent_messages": [
            {
                "role": row.get("role"),
                "skill": row.get("skill"),
                "content": " ".join(str(row.get("content", "")).split())[:220],
            }
            for row in memory.get("recent_messages", [])
        ],
    }


def _compact_pending(pending: dict[str, Any] | None) -> dict[str, Any] | None:
    if not pending:
        return None
    return {
        "topic": pending.get("topic"),
        "question": pending.get("question"),
        "expected_points": pending.get("expected_points", []),
        "status": pending.get("status"),
        "evidence_chunks": [item.get("chunk_id") for item in pending.get("evidence", [])],
    }


def _llm_enabled() -> bool:
    flag = os.getenv("TUTOR_USE_LLM")
    if flag is not None:
        return flag.strip().lower() not in {"0", "false", "no", "off"}
    return True


def _to_markdown(report: dict[str, Any]) -> str:
    lines = [
        "# Observação Longa do Fluxo tutor-revisa",
        "",
        f"LLM ativo: {report['llm_enabled']}.",
        f"Provider: {report.get('provider') or 'não informado'}.",
        f"Modelo: {report.get('model') or 'não informado'}.",
        f"Aluno simulado: `{report['user_id']}`.",
        "",
        "## Resumo Técnico",
        "",
        f"- Sessões executadas: {len(report['sessions'])}",
        f"- Turnos executados: {sum(len(session['turns']) for session in report['sessions'])}",
        f"- Contagens finais de memória: `{json.dumps(report['final_counts'], ensure_ascii=False)}`",
        "",
        "Memória final compacta:",
        "",
        "```json",
        json.dumps(report["final_memory"], ensure_ascii=False, indent=2),
        "```",
        "",
        "## Interações",
    ]
    for session in report["sessions"]:
        lines.extend(["", f"### {session['name']}", "", session["goal"], ""])
        for turn in session["turns"]:
            topic = turn.get("topic_context") or {}
            lines.extend(
                [
                    f"#### Turno {turn['index']}",
                    "",
                    "Aluno:",
                    "",
                    "```text",
                    turn["input"],
                    "```",
                    "",
                    (
                        f"Rota: skill=`{turn.get('skill')}`, intent=`{turn.get('intent')}`, "
                        f"source=`{turn.get('intent_source')}`, action=`{turn.get('pending_review_action')}`"
                    ),
                    "",
                    f"Tópico: `{topic.get('topic_id') or ''}` / `{topic.get('topic_name') or ''}`",
                    "",
                    f"Sinais de memória usados: `{turn.get('memory_signals_used') or []}`",
                    "",
                    "Revisão pendente após o turno:",
                    "",
                    "```json",
                    json.dumps(_compact_pending(turn.get("pending_review")), ensure_ascii=False, indent=2),
                    "```",
                    "",
                    "Resposta do tutor:",
                    "",
                    "```text",
                    turn["answer"],
                    "```",
                ]
            )
            if turn.get("automatic_notes"):
                lines.extend(["", "Notas automáticas:", ""])
                for note in turn["automatic_notes"]:
                    lines.append(f"- {note}")
            lines.append("")
    lines.extend(
        [
            "## Análise Crítica",
            "",
            *_analysis_lines(report),
            "",
            "## Sugestões Para Próxima Sprint",
            "",
            *_suggestion_lines(report),
            "",
        ]
    )
    return "\n".join(lines)


def _analysis_lines(report: dict[str, Any]) -> list[str]:
    turns = [turn for session in report["sessions"] for turn in session["turns"]]
    answers = [str(turn.get("answer", "")) for turn in turns]
    old_contract = sum("Sua resposta foi comparada" in answer or "pontos esperados" in answer.lower() for answer in answers)
    expected_answers = [answer for answer in answers if "Resposta esperada:" in answer]
    hints_generic = sum("Pense nos termos centrais" in answer for answer in answers)
    exposed_internal = sum(any(term in answer.lower() for term in ("mcp", "chunk", "corpus")) for answer in answers)
    lines = [
        f"- Turnos analisados: {len(turns)}.",
        f"- Avaliações com `Resposta esperada:`: {len(expected_answers)}.",
        f"- Ocorrências do contrato antigo (`Sua resposta foi comparada` / `pontos esperados`): {old_contract}.",
        f"- Dicas ainda genéricas com `Pense nos termos centrais`: {hints_generic}.",
        f"- Respostas com termos internos expostos: {exposed_internal}.",
    ]
    if expected_answers:
        lines.extend(["", "Exemplos de resposta esperada observados:", ""])
        for answer in expected_answers[:3]:
            lines.append("- " + _section_excerpt(answer, "Resposta esperada:", ("Próximo passo:", "Material para revisar:")))
    return lines


def _suggestion_lines(report: dict[str, Any]) -> list[str]:
    text = "\n".join(str(turn.get("answer", "")) for session in report["sessions"] for turn in session["turns"])
    suggestions = []
    if "Pense nos termos centrais" in text:
        suggestions.append("- Melhorar a geração de dicas para usar pistas parciais em vez de repetir a pergunta.")
    if any(term in text.lower() for term in ("according to", "texto fornecido")):
        suggestions.append("- Reforçar lint textual contra mistura de idioma e referências ao texto/base.")
    if not suggestions:
        suggestions.append("- Ler manualmente os turnos de revisão com resposta esperada e ajustar a régua pedagógica se ela ficar rígida demais.")
    return suggestions


def _section_excerpt(answer: str, title: str, next_titles: tuple[str, ...]) -> str:
    start = answer.find(title)
    if start == -1:
        return ""
    body_start = start + len(title)
    end_positions = [pos for next_title in next_titles if (pos := answer.find(next_title, body_start)) != -1]
    end = min(end_positions) if end_positions else len(answer)
    return " ".join(answer[body_start:end].split())[:320]


if __name__ == "__main__":
    asyncio.run(main())
