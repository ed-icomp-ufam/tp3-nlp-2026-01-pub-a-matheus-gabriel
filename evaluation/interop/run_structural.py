from __future__ import annotations

import argparse
import asyncio
import csv
import json
import os
import subprocess
import time
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable, Iterator

from agent.mcp_client import ALLOWED_TOOLS
from agent.rag import SEED
from evaluation.structural.appendix_a_cases import CASES


ARTIFACTS = ("run.json", "responses.jsonl", "mcp_calls.jsonl", "evaluation_template.csv", "summary.md")
DEFAULT_STUDENT_ID = "interop_b_p7_structural"
DEFAULT_SKILL = "tutor-explica"
DEFAULT_K = 5


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


async def run_structural_suite(
    *,
    config_path: str | Path,
    partner_id: str,
    student_id: str,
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

    responses: list[dict[str, Any]] = []
    mcp_calls: list[dict[str, Any]] = []
    errors: list[dict[str, Any]] = []
    started_at = utc_now()
    factory = loop_factory or _default_loop_factory

    run: dict[str, Any] = {
        "partner_id": partner_id,
        "config_path": str(config_path),
        "student_id": student_id,
        "memory_path": str(memory),
        "log_path": str(tutor_log),
        "output_path": str(output_path),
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
        "items_total": len(CASES),
        "items_executed": 0,
        "technical_success_count": 0,
        "technical_error_items": [],
        "same_session": False,
        "session_ids": [],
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
        except Exception as exc:  # noqa: BLE001 - runner must preserve artifacts
            errors.append(_error_payload(exc))
        else:
            for order, case in enumerate(CASES, start=1):
                response_record, item_calls = await _run_item(loop, case, order)
                responses.append(response_record)
                mcp_calls.extend(item_calls)
                if response_record["success"]:
                    run["technical_success_count"] += 1
                else:
                    run["technical_error_items"].append(case["item_id"])
                    if response_record["error"]:
                        errors.append(response_record["error"])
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

    run["items_executed"] = len(responses)
    run["session_ids"] = sorted({str(item.get("session_id")) for item in responses if item.get("session_id")})
    run["same_session"] = len(run["session_ids"]) == 1 and bool(run["session_ids"])
    run["disallowed_tool_calls"] = [
        call for call in mcp_calls if call.get("tool") not in ALLOWED_TOOLS
    ]
    run["finished_at"] = utc_now()
    _write_artifacts(output_path, run, responses, mcp_calls)
    return run


async def _run_item(loop: Any, case: dict[str, Any], order: int) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    started_at = utc_now()
    started = time.perf_counter()
    error = None
    answer = ""
    state: dict[str, Any] = {}
    try:
        answer = await loop.handle(case["prompt"])
        state = getattr(loop, "last_state", {}) or {}
        success = True
    except Exception as exc:  # noqa: BLE001 - controlled stop on technical error
        error = _error_payload(exc)
        state = getattr(loop, "last_state", {}) or {}
        success = False
    finished_at = utc_now()
    latency_ms = int((time.perf_counter() - started) * 1000)
    citations = state.get("citations", []) if isinstance(state, dict) else []
    selected = state.get("selected_evidence", []) if isinstance(state, dict) else []
    calls = _mcp_calls_for_item(case["item_id"], state)
    record = {
        "item_id": case["item_id"],
        "order": order,
        "name": case["name"],
        "prompt": case["prompt"],
        "response": answer,
        "skill": state.get("skill") or DEFAULT_SKILL,
        "session_id": state.get("session_id") or getattr(loop, "session_id", None),
        "started_at": started_at,
        "finished_at": finished_at,
        "latency_ms": latency_ms,
        "citations": citations,
        "retrieved_chunk_ids": _chunk_ids(selected),
        "success": success,
        "error": error,
    }
    return record, calls


def _mcp_calls_for_item(item_id: int, state: dict[str, Any]) -> list[dict[str, Any]]:
    raw_calls = state.get("tool_calls", []) if isinstance(state, dict) else []
    chunks = _chunk_ids(state.get("chunks", [])) if isinstance(state, dict) else []
    selected = _chunk_ids(state.get("selected_evidence", [])) if isinstance(state, dict) else []
    rows = []
    for call in raw_calls:
        tool = call.get("tool")
        returned = []
        if tool == "corpus_query":
            returned = chunks
        elif tool == "get_chunk":
            returned = selected
        rows.append(
            {
                "item_id": item_id,
                "tool": tool,
                "arguments": call.get("args", {}),
                "latency_ms": call.get("latency_ms"),
                "success": call.get("ok") is not False,
                "error": call.get("error"),
                "returned_chunk_ids": returned,
            }
        )
    return rows


def _chunk_ids(chunks: Any) -> list[str]:
    if not isinstance(chunks, list):
        return []
    return [str(chunk.get("chunk_id")) for chunk in chunks if isinstance(chunk, dict) and chunk.get("chunk_id")]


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


def _prepare_output_dir(output_path: Path, *, force: bool) -> None:
    existing = [output_path / name for name in ARTIFACTS]
    if not force and any(path.exists() for path in existing):
        raise FileExistsError(f"Artefatos estruturais ja existem em {output_path}. Use --force para sobrescrever.")
    output_path.mkdir(parents=True, exist_ok=True)


def _write_artifacts(
    output_path: Path,
    run: dict[str, Any],
    responses: list[dict[str, Any]],
    mcp_calls: list[dict[str, Any]],
) -> None:
    (output_path / "run.json").write_text(json.dumps(run, ensure_ascii=False, indent=2), encoding="utf-8")
    _write_jsonl(output_path / "responses.jsonl", responses)
    _write_jsonl(output_path / "mcp_calls.jsonl", mcp_calls)
    _write_evaluation_template(output_path / "evaluation_template.csv")
    (output_path / "summary.md").write_text(_summary_markdown(run), encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")


def _write_evaluation_template(path: Path) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["item_id", "passed", "evaluator", "justification", "citation_valid", "notes"],
        )
        writer.writeheader()
        for case in CASES:
            writer.writerow(
                {
                    "item_id": case["item_id"],
                    "passed": "",
                    "evaluator": "",
                    "justification": "",
                    "citation_valid": "",
                    "notes": "",
                }
            )


def _summary_markdown(run: dict[str, Any]) -> str:
    error_items = ", ".join(str(item) for item in run.get("technical_error_items", [])) or "nenhum"
    lines = [
        f"# Suíte Estrutural Fase 2 - {run.get('partner_id')}",
        "",
        f"- Parceiro: `{run.get('partner_id')}`",
        f"- Servidor ativo: `{run.get('active_server') or 'nao identificado'}`",
        f"- Disciplina: {run.get('discipline') or 'nao identificado'}",
        f"- Área: {run.get('area') or 'nao identificado'}",
        f"- Corpus hash: `{run.get('corpus_hash') or 'nao identificado'}`",
        f"- Itens executados: {run.get('items_executed')}/{run.get('items_total')}",
        f"- Execuções técnicas bem-sucedidas: {run.get('technical_success_count')}",
        f"- Itens com erro técnico: {error_items}",
        f"- Memória: `{run.get('memory_path')}`",
        f"- Logs do tutor: `{run.get('log_path')}`",
        "",
        "## Artefatos",
        "",
        f"- `{Path(run.get('output_path', '.')) / 'run.json'}`",
        f"- `{Path(run.get('output_path', '.')) / 'responses.jsonl'}`",
        f"- `{Path(run.get('output_path', '.')) / 'mcp_calls.jsonl'}`",
        f"- `{Path(run.get('output_path', '.')) / 'evaluation_template.csv'}`",
        f"- `{Path(run.get('output_path', '.')) / 'summary.md'}`",
        "",
        "A avaliação manual ainda precisa ser preenchida em `evaluation_template.csv`.",
    ]
    return "\n".join(lines) + "\n"


def _safe_llm_config() -> dict[str, Any]:
    try:
        from agent.llm import get_llm_config

        return get_llm_config()
    except Exception as exc:  # noqa: BLE001 - metadata should not block artifact generation
        return {"error": str(exc)}


def _safe_llm_field(field: str) -> Any:
    return _safe_llm_config().get(field)


def _current_commit() -> str | None:
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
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
    parser = argparse.ArgumentParser(description="Executa a Suite Estrutural da Fase 2 com um parceiro MCP.")
    parser.add_argument("--config", required=True, help="Caminho da configuracao MCP externa.")
    parser.add_argument("--partner-id", required=True, help="Identificador auditavel do parceiro.")
    parser.add_argument("--student-id", required=True, help="Identificador isolado do aluno/sessao experimental.")
    parser.add_argument("--output", required=True, help="Diretorio de saida dos artefatos.")
    parser.add_argument("--memory", required=True, help="Arquivo SQLite isolado para memoria do tutor.")
    parser.add_argument("--log-path", required=True, help="Arquivo JSONL isolado para logs do tutor.")
    parser.add_argument("--force", action="store_true", help="Sobrescreve artefatos existentes no diretorio de saida.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = asyncio.run(
        run_structural_suite(
            config_path=args.config,
            partner_id=args.partner_id,
            student_id=args.student_id,
            output=args.output,
            memory_path=args.memory,
            log_path=args.log_path,
            force=args.force,
        )
    )
    print(
        f"structural {args.partner_id} executed={result['items_executed']}/"
        f"{result['items_total']} success={result['technical_success_count']}"
    )


if __name__ == "__main__":
    main()
