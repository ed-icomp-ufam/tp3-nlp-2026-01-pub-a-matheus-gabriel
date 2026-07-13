from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import re
import subprocess
import time
from contextlib import contextmanager
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Iterator

from agent.mcp_client import ALLOWED_TOOLS
from agent.rag import SEED


REQUIRED_COLUMNS = [
    "question_id",
    "enade_year",
    "question_number",
    "question_type",
    "official_url",
    "official_answer",
    "official_answer_reference",
    "topic",
    "included",
    "notes",
]
ARTIFACTS = (
    "run.json",
    "responses.jsonl",
    "mcp_calls.jsonl",
    "objective_scores.csv",
    "discursive_evaluation_template.csv",
    "citation_evaluation_template.csv",
    "summary.md",
)
QUESTION_TYPES = {"multiple_choice", "discursive"}
DEFAULT_SKILL = "tutor-simulado"
DEFAULT_K = 5


class CatalogValidationError(ValueError):
    pass


@dataclass(frozen=True)
class Question:
    question_id: str
    enade_year: str
    question_number: str
    question_type: str
    official_url: str
    official_answer: str
    official_answer_reference: str
    topic: str
    included: bool
    notes: str


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def load_question_catalog(path: str | Path, *, enforce_count: bool = True) -> list[Question]:
    with Path(path).open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        missing = [column for column in REQUIRED_COLUMNS if column not in (reader.fieldnames or [])]
        if missing:
            raise CatalogValidationError(f"Catalogo sem colunas obrigatorias: {missing}")
        rows = [dict(row) for row in reader]
    questions = [_row_to_question(row) for row in rows]
    _validate_questions(questions, enforce_count=enforce_count)
    return [question for question in questions if question.included]


def load_question_texts(path: str | Path) -> dict[str, str]:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise CatalogValidationError("question_texts deve ser um objeto JSON indexado por question_id")
    texts: dict[str, str] = {}
    for question_id, value in data.items():
        if isinstance(value, str):
            text = value
        elif isinstance(value, dict) and isinstance(value.get("text"), str):
            text = value["text"]
        else:
            raise CatalogValidationError(f"Texto local invalido para questao {question_id!r}")
        if not text.strip():
            raise CatalogValidationError(f"Texto local vazio para questao {question_id!r}")
        texts[str(question_id)] = text
    return texts


def validate_question_texts(questions: list[Question], texts: dict[str, str]) -> None:
    missing = [question.question_id for question in questions if question.question_id not in texts]
    if missing:
        raise CatalogValidationError(f"Questoes selecionadas sem texto local: {missing}")


def extract_objective_answer(answer: str) -> tuple[str, str]:
    matches = re.findall(r"(?im)^Alternativa:\s*([A-E]|indeterminada)\b", answer.strip())
    unique = sorted({match.upper() for match in matches})
    if len(unique) == 1:
        return unique[0], ""
    if not unique:
        return "", "alternativa final nao encontrada"
    return "", f"alternativa ambigua: {unique}"


async def run_content_suite(
    *,
    config_path: str | Path,
    partner_id: str,
    student_id: str,
    questions_path: str | Path,
    question_texts_path: str | Path,
    output: str | Path,
    memory_path: str | Path,
    log_path: str | Path,
    loop_factory: Callable[..., Any] | None = None,
    force: bool = False,
) -> dict[str, Any]:
    output_path = Path(output)
    memory = Path(memory_path)
    tutor_log = Path(log_path)
    _prepare_output_dir(output_path, force=force)

    questions = load_question_catalog(questions_path, enforce_count=True)
    texts = load_question_texts(question_texts_path)
    validate_question_texts(questions, texts)

    responses: list[dict[str, Any]] = []
    mcp_calls: list[dict[str, Any]] = []
    objective_scores: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    factory = loop_factory or _default_loop_factory
    started_at = utc_now()
    run: dict[str, Any] = {
        "partner_id": partner_id,
        "config_path": str(config_path),
        "student_id": student_id,
        "memory_path": str(memory),
        "log_path": str(tutor_log),
        "output_path": str(output_path),
        "questions_path": str(questions_path),
        "question_texts_path": str(question_texts_path),
        "skill": DEFAULT_SKILL,
        "started_at": started_at,
        "finished_at": "",
        "commit": _current_commit(),
        "active_server": "",
        "discipline": None,
        "area": None,
        "corpus_hash": None,
        "model": _safe_llm_field("model"),
        "provider": _safe_llm_field("provider"),
        "temperature": 0,
        "seed": SEED,
        "k": DEFAULT_K,
        "filters": None,
        "questions_total": len(questions),
        "questions_executed": 0,
        "technical_success_count": 0,
        "technical_error_questions": [],
        "question_refs": [
            {
                "question_id": question.question_id,
                "enade_year": question.enade_year,
                "question_number": question.question_number,
                "question_type": question.question_type,
                "topic": question.topic,
                "official_url": question.official_url,
            }
            for question in questions
        ],
        "session_ids": [],
        "same_session": False,
        "disallowed_tool_calls": [],
        "errors": errors,
    }

    loop = factory(
        config_path=Path(config_path),
        student_id=student_id,
        memory_path=memory,
        log_path=tutor_log,
    )

    with _temporary_env({"TUTOR_MCP_CONFIG": str(config_path), "TUTOR_LOG_PATH": str(tutor_log)}):
        try:
            await loop.setup()
            run["active_server"] = str(getattr(getattr(loop, "client", None), "active_server", "") or "")
        except Exception as exc:  # noqa: BLE001
            errors.append(_error_payload(exc))
        else:
            for order, question in enumerate(questions, start=1):
                response, calls = await _run_question(loop, question, texts[question.question_id], order)
                responses.append(response)
                mcp_calls.extend(calls)
                if question.question_type == "multiple_choice":
                    objective_scores.append(_objective_score(question, response))
                if response["success"]:
                    run["technical_success_count"] += 1
                else:
                    run["technical_error_questions"].append(question.question_id)
                    if response["error"]:
                        errors.append(response["error"])
                    break

                state = getattr(loop, "last_state", {}) or {}
                run["active_server"] = state.get("active_server") or run["active_server"]
                run["discipline"] = state.get("discipline") or run["discipline"]
                topics = state.get("topics", {}) if isinstance(state.get("topics", {}), dict) else {}
                run["area"] = topics.get("area") or run["area"]
                run["corpus_hash"] = state.get("corpus_hash") or topics.get("corpus_hash") or run["corpus_hash"]

    close = getattr(getattr(loop, "client", None), "close", None)
    if callable(close):
        try:
            await close()
        except Exception as exc:  # noqa: BLE001 - preserve artifacts on shutdown
            errors.append(_error_payload(exc))

    run["questions_executed"] = len(responses)
    run["session_ids"] = sorted({str(item.get("session_id")) for item in responses if item.get("session_id")})
    run["same_session"] = len(run["session_ids"]) == 1 and bool(run["session_ids"])
    run["disallowed_tool_calls"] = [call for call in mcp_calls if call.get("tool") not in ALLOWED_TOOLS]
    run["finished_at"] = utc_now()
    _write_artifacts(output_path, run, responses, mcp_calls, objective_scores, questions)
    return run


async def _run_question(loop: Any, question: Question, text: str, order: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    prompt = _build_prompt(question, text)
    started_at = utc_now()
    started = time.perf_counter()
    answer = ""
    error = None
    state: dict[str, Any] = {}
    try:
        answer = await loop.handle(prompt)
        state = getattr(loop, "last_state", {}) or {}
        success = True
    except Exception as exc:  # noqa: BLE001
        error = _error_payload(exc)
        state = getattr(loop, "last_state", {}) or {}
        success = False
    finished_at = utc_now()
    selected = state.get("selected_evidence", []) if isinstance(state, dict) else []
    response = {
        "question_id": question.question_id,
        "order": order,
        "enade_year": question.enade_year,
        "question_number": question.question_number,
        "question_type": question.question_type,
        "topic": question.topic,
        "official_url": question.official_url,
        "prompt": prompt,
        "response": answer,
        "predicted_answer": extract_objective_answer(answer)[0] if question.question_type == "multiple_choice" else "",
        "justification": _section(answer, "Justificativa curta:", "Fontes:"),
        "discursive_answer": _section(answer, "Resposta:", "Fontes:") if question.question_type == "discursive" else "",
        "skill": state.get("skill") or DEFAULT_SKILL,
        "session_id": state.get("session_id") or getattr(loop, "session_id", None),
        "started_at": started_at,
        "finished_at": finished_at,
        "latency_ms": int((time.perf_counter() - started) * 1000),
        "citations": state.get("citations", []) if isinstance(state, dict) else [],
        "retrieved_chunk_ids": _chunk_ids(selected),
        "success": success,
        "error": error,
    }
    return response, _mcp_calls_for_question(question.question_id, state)


def _build_prompt(question: Question, text: str) -> str:
    kind = "questao objetiva" if question.question_type == "multiple_choice" else "questao discursiva"
    return (
        f"Modo ENADE ({kind}). Responda em formato de prova, usando a skill tutor-simulado.\n\n"
        f"Questao {question.enade_year}/{question.question_number}:\n{text.strip()}"
    )


def _objective_score(question: Question, response: dict[str, Any]) -> dict[str, Any]:
    predicted, note = extract_objective_answer(str(response.get("response") or ""))
    official = question.official_answer.strip().upper()
    return {
        "question_id": question.question_id,
        "official_answer": official,
        "predicted_answer": predicted,
        "correct": str(predicted == official) if predicted else "",
        "execution_success": str(bool(response.get("success"))),
        "notes": note,
    }


def _mcp_calls_for_question(question_id: str, state: dict[str, Any]) -> list[dict[str, Any]]:
    raw_calls = state.get("tool_calls", []) if isinstance(state, dict) else []
    chunks = _chunk_ids(state.get("chunks", [])) if isinstance(state, dict) else []
    selected = _chunk_ids(state.get("selected_evidence", [])) if isinstance(state, dict) else []
    rows = []
    for call in raw_calls:
        tool = call.get("tool")
        returned = chunks if tool == "corpus_query" else selected if tool == "get_chunk" else []
        rows.append(
            {
                "question_id": question_id,
                "tool": tool,
                "arguments": call.get("args", {}),
                "latency_ms": call.get("latency_ms"),
                "success": call.get("ok") is not False,
                "error": call.get("error"),
                "returned_chunk_ids": returned,
            }
        )
    return rows


def _row_to_question(row: dict[str, str]) -> Question:
    return Question(
        question_id=(row.get("question_id") or "").strip(),
        enade_year=(row.get("enade_year") or "").strip(),
        question_number=(row.get("question_number") or "").strip(),
        question_type=(row.get("question_type") or "").strip(),
        official_url=(row.get("official_url") or "").strip(),
        official_answer=(row.get("official_answer") or "").strip(),
        official_answer_reference=(row.get("official_answer_reference") or "").strip(),
        topic=(row.get("topic") or "").strip(),
        included=_truthy(row.get("included")),
        notes=(row.get("notes") or "").strip(),
    )


def _validate_questions(questions: list[Question], *, enforce_count: bool) -> None:
    included = [question for question in questions if question.included]
    if enforce_count and not (20 <= len(included) <= 30):
        raise CatalogValidationError(f"Catalogo deve selecionar entre 20 e 30 questoes; encontrou {len(included)}")
    ids = [question.question_id for question in questions if question.question_id]
    duplicates = sorted({question_id for question_id in ids if ids.count(question_id) > 1})
    if duplicates:
        raise CatalogValidationError(f"question_id duplicado: {duplicates}")
    for question in included:
        if not question.question_id:
            raise CatalogValidationError("Questao incluida sem question_id")
        if question.question_type not in QUESTION_TYPES:
            raise CatalogValidationError(f"question_type invalido em {question.question_id}: {question.question_type!r}")
        if not question.official_url:
            raise CatalogValidationError(f"Questao {question.question_id} sem official_url")
        if question.question_type == "multiple_choice" and not question.official_answer:
            raise CatalogValidationError(f"Questao objetiva {question.question_id} sem official_answer")
        if question.question_type == "discursive" and not question.official_answer_reference:
            raise CatalogValidationError(f"Questao discursiva {question.question_id} sem official_answer_reference")


def _truthy(value: Any) -> bool:
    return str(value or "").strip().lower() in {"1", "true", "yes", "y", "sim", "s"}


def _prepare_output_dir(output_path: Path, *, force: bool) -> None:
    existing = [output_path / name for name in ARTIFACTS]
    if not force and any(path.exists() for path in existing):
        raise FileExistsError(f"Artefatos ENADE ja existem em {output_path}. Use --force para sobrescrever.")
    output_path.mkdir(parents=True, exist_ok=True)


def _write_artifacts(
    output_path: Path,
    run: dict[str, Any],
    responses: list[dict[str, Any]],
    mcp_calls: list[dict[str, Any]],
    objective_scores: list[dict[str, Any]],
    questions: list[Question],
) -> None:
    (output_path / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_jsonl(output_path / "responses.jsonl", responses)
    _write_jsonl(output_path / "mcp_calls.jsonl", mcp_calls)
    _write_csv(output_path / "objective_scores.csv", objective_scores, ["question_id", "official_answer", "predicted_answer", "correct", "execution_success", "notes"])
    _write_discursive_template(output_path / "discursive_evaluation_template.csv", questions)
    _write_citation_template(output_path / "citation_evaluation_template.csv", questions)
    (output_path / "summary.md").write_text(_summary_markdown(run), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_discursive_template(path: Path, questions: list[Question]) -> None:
    rows = [
        {"question_id": q.question_id, "evaluator": "", "utility": "", "coherence": "", "answer_fidelity": "", "tone_adequacy": "", "notes": ""}
        for q in questions
        if q.question_type == "discursive"
    ]
    _write_csv(path, rows, ["question_id", "evaluator", "utility", "coherence", "answer_fidelity", "tone_adequacy", "notes"])


def _write_citation_template(path: Path, questions: list[Question]) -> None:
    rows = [
        {"question_id": q.question_id, "evaluator": "", "citation_present": "", "citation_correct": "", "claim_supported": "", "hallucination": "", "justification": ""}
        for q in questions
    ]
    _write_csv(path, rows, ["question_id", "evaluator", "citation_present", "citation_correct", "claim_supported", "hallucination", "justification"])


def _summary_markdown(run: dict[str, Any]) -> str:
    error_questions = ", ".join(run.get("technical_error_questions", [])) or "nenhuma"
    return "\n".join(
        [
            f"# Suíte de Conteúdo ENADE - {run.get('partner_id')}",
            "",
            f"- Parceiro: `{run.get('partner_id')}`",
            f"- Disciplina: {run.get('discipline') or 'nao identificado'}",
            f"- Área: {run.get('area') or 'nao identificado'}",
            f"- Corpus hash: `{run.get('corpus_hash') or 'nao identificado'}`",
            f"- Questões executadas: {run.get('questions_executed')}/{run.get('questions_total')}",
            f"- Execuções técnicas bem-sucedidas: {run.get('technical_success_count')}",
            f"- Questões com erro técnico: {error_questions}",
            f"- Memória: `{run.get('memory_path')}`",
            f"- Logs do tutor: `{run.get('log_path')}`",
            "",
            "Os templates humanos de discursivas e citações ainda precisam ser preenchidos.",
        ]
    ) + "\n"


def _chunk_ids(chunks: Any) -> list[str]:
    if not isinstance(chunks, list):
        return []
    return [str(chunk.get("chunk_id")) for chunk in chunks if isinstance(chunk, dict) and chunk.get("chunk_id")]


def _section(answer: str, start_title: str, end_title: str) -> str:
    start = answer.find(start_title)
    if start == -1:
        return ""
    body_start = start + len(start_title)
    end = answer.find(end_title, body_start)
    return answer[body_start:end if end != -1 else len(answer)].strip()


def _default_loop_factory(*, config_path: Path, student_id: str, memory_path: Path, log_path: Path) -> Any:
    from agent.loop import TutorLoop
    from agent.mcp_client import ContentMCPClient
    from agent.memory import MemoryStore

    log_path.parent.mkdir(parents=True, exist_ok=True)
    return TutorLoop(
        user_id=student_id,
        client=ContentMCPClient(config_path),
        memory_store=MemoryStore(memory_path),
    )


def _safe_llm_config() -> dict[str, Any]:
    try:
        from agent.llm import get_llm_config

        return get_llm_config()
    except Exception as exc:  # noqa: BLE001
        return {"error": str(exc)}


def _safe_llm_field(field: str) -> Any:
    return _safe_llm_config().get(field)


def _current_commit() -> str | None:
    try:
        result = subprocess.run(["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True)
    except Exception:
        return None
    return result.stdout.strip() or None


def _error_payload(exc: Exception) -> dict[str, Any]:
    return {"type": exc.__class__.__name__, "message": str(exc)}


@contextmanager
def _temporary_env(values: dict[str, str]) -> Iterator[None]:
    previous = {key: os.environ.get(key) for key in values}
    os.environ.update(values)
    try:
        yield
    finally:
        for key, old_value in previous.items():
            if old_value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = old_value


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Executa a Suite de Conteudo ENADE da Fase 2.")
    parser.add_argument("--config", required=True, help="Caminho da configuracao MCP externa.")
    parser.add_argument("--partner-id", required=True, help="Identificador auditavel do parceiro.")
    parser.add_argument("--student-id", required=True, help="Identificador isolado do experimento.")
    parser.add_argument("--questions", required=True, help="Catalogo CSV versionavel de questoes.")
    parser.add_argument("--question-texts", required=True, help="JSON local ignorado pelo Git com textos completos.")
    parser.add_argument("--output", required=True, help="Diretorio de saida dos artefatos.")
    parser.add_argument("--memory", required=True, help="Arquivo SQLite isolado para memoria do tutor.")
    parser.add_argument("--log-path", required=True, help="Arquivo JSONL isolado para logs do tutor.")
    parser.add_argument("--force", action="store_true", help="Sobrescreve artefatos existentes no diretorio de saida.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = asyncio.run(
        run_content_suite(
            config_path=args.config,
            partner_id=args.partner_id,
            student_id=args.student_id,
            questions_path=args.questions,
            question_texts_path=args.question_texts,
            output=args.output,
            memory_path=args.memory,
            log_path=args.log_path,
            force=args.force,
        )
    )
    print(
        f"content {args.partner_id} executed={result['questions_executed']}/"
        f"{result['questions_total']} success={result['technical_success_count']}"
    )


if __name__ == "__main__":
    main()
