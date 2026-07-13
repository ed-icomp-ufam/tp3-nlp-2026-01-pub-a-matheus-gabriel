from __future__ import annotations

import argparse
import asyncio
import json
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Callable

from agent.mcp_client import ALLOWED_TOOLS, ContentMCPClient, MCPContractError


REQUIRED_TOOLS = sorted(ALLOWED_TOOLS)


@dataclass
class TimedCall:
    tool: str
    arguments: dict[str, Any]
    started_at: str
    finished_at: str
    latency_ms: int
    success: bool
    error: dict[str, Any] | None = None


def utc_now() -> str:
    return datetime.now(UTC).isoformat()


def validate_chunk_metadata(chunk: dict[str, Any]) -> tuple[bool, list[str]]:
    checks = {
        "source": bool(chunk.get("source_url") or chunk.get("source_id") or chunk.get("source")),
        "evaluator_score": chunk.get("evaluator_score") is not None or chunk.get("score") is not None,
        "collected_at": bool(chunk.get("collected_at") or chunk.get("collection_date")),
        "topics": bool(chunk.get("topics")),
        "raw_content_hash": bool(chunk.get("raw_content_hash") or chunk.get("content_hash")),
        "discipline_or_area": bool(chunk.get("discipline") or chunk.get("area")),
        "corpus_hash": bool(chunk.get("corpus_hash")),
    }
    missing = [field for field, ok in checks.items() if not ok]
    return not missing, missing


async def run_smoke(
    *,
    config_path: str | Path,
    partner_id: str,
    query: str,
    output: str | Path,
    client_factory: Callable[[str | Path], Any] = ContentMCPClient,
    force: bool = False,
) -> dict[str, Any]:
    output_path = Path(output)
    _prepare_output_dir(output_path, force=force)
    started_at = utc_now()
    calls: list[TimedCall] = []
    errors: list[dict[str, Any]] = []
    client = client_factory(config_path)
    result: dict[str, Any] = {
        "partner_id": partner_id,
        "config_path": str(config_path),
        "started_at": started_at,
        "finished_at": "",
        "success": False,
        "active_server": "",
        "transport": "",
        "available_tools": [],
        "required_tools_present": False,
        "list_topics_success": False,
        "corpus_query_success": False,
        "get_chunk_success": False,
        "round_trip_success": False,
        "metadata_complete": False,
        "discipline": None,
        "area": None,
        "corpus_hash": None,
        "query": query,
        "returned_chunk_id": None,
        "errors": errors,
    }

    try:
        await _timed_call(calls, "connect", {}, client.connect)
        result["active_server"] = getattr(client, "active_server", "")
        config = getattr(client, "config", {}) or {}
        active = result["active_server"]
        server = next((item for item in config.get("servers", []) if item.get("name") == active), {})
        result["transport"] = server.get("transport", "")
        available_tools = list(getattr(client, "available_tools", []))
        result["available_tools"] = available_tools
        result["required_tools_present"] = all(tool in available_tools for tool in REQUIRED_TOOLS)

        topics = await _timed_call(calls, "list_topics", {}, client.list_topics)
        result["list_topics_success"] = True
        result["discipline"] = topics.get("discipline")
        result["area"] = topics.get("area")
        result["corpus_hash"] = topics.get("corpus_hash")

        query_data = await _timed_call(
            calls,
            "corpus_query",
            {"query": query, "k": 3, "filters": None},
            client.corpus_query,
            query,
            3,
            None,
        )
        result["corpus_query_success"] = True
        chunks = query_data.get("chunks", [])
        if not chunks:
            raise MCPContractError(
                "corpus_query nao retornou chunks",
                tool="corpus_query",
                server=result["active_server"],
                detail={"returned": query_data.get("returned", 0)},
            )
        chunk_id = chunks[0].get("chunk_id")
        result["returned_chunk_id"] = chunk_id
        if not chunk_id:
            raise MCPContractError(
                "corpus_query retornou chunk sem chunk_id",
                tool="corpus_query",
                server=result["active_server"],
                detail={"chunk": chunks[0]},
            )

        chunk_data = await _timed_call(calls, "get_chunk", {"chunk_id": chunk_id}, client.get_chunk, chunk_id)
        result["get_chunk_success"] = True
        returned_chunk = chunk_data.get("chunk", chunk_data)
        result["round_trip_success"] = returned_chunk.get("chunk_id") == chunk_id
        metadata_ok, missing_metadata = validate_chunk_metadata(returned_chunk)
        result["metadata_complete"] = metadata_ok
        if missing_metadata:
            errors.append({"code": "MISSING_METADATA", "fields": missing_metadata})

        used_tools = [call.tool for call in calls if call.tool in ALLOWED_TOOLS]
        result["success"] = (
            result["required_tools_present"]
            and result["list_topics_success"]
            and result["corpus_query_success"]
            and result["get_chunk_success"]
            and result["round_trip_success"]
            and result["metadata_complete"]
            and all(tool in ALLOWED_TOOLS for tool in used_tools)
            and not errors
        )
    except Exception as exc:  # noqa: BLE001 - smoke must always write diagnostics
        errors.append(_error_payload(exc))
    finally:
        close = getattr(client, "close", None)
        if callable(close):
            try:
                await close()
            except Exception as exc:  # noqa: BLE001 - preserve diagnostics on shutdown
                errors.append(_error_payload(exc))
        elif hasattr(client, "_client"):
            client._client = None
        result["finished_at"] = utc_now()
        _write_artifacts(output_path, result, calls)

    return result


async def _timed_call(
    calls: list[TimedCall],
    tool: str,
    arguments: dict[str, Any],
    func: Callable[..., Any],
    *args: Any,
) -> Any:
    started = utc_now()
    start_time = datetime.now(UTC)
    try:
        value = await func(*args)
    except Exception as exc:
        finished = utc_now()
        latency_ms = int((datetime.now(UTC) - start_time).total_seconds() * 1000)
        calls.append(TimedCall(tool, _safe_arguments(arguments), started, finished, latency_ms, False, _error_payload(exc)))
        raise
    finished = utc_now()
    latency_ms = int((datetime.now(UTC) - start_time).total_seconds() * 1000)
    calls.append(TimedCall(tool, _safe_arguments(arguments), started, finished, latency_ms, True, None))
    return value


def _safe_arguments(arguments: dict[str, Any]) -> dict[str, Any]:
    safe = dict(arguments)
    if "query" in safe and isinstance(safe["query"], str):
        safe["query"] = safe["query"][:240]
    return safe


def _error_payload(exc: Exception) -> dict[str, Any]:
    payload = {"type": exc.__class__.__name__, "message": str(exc)}
    if isinstance(exc, MCPContractError):
        payload.update({"tool": exc.tool, "server": exc.server, "detail": exc.detail})
    return payload


def _prepare_output_dir(output_path: Path, *, force: bool) -> None:
    existing = [output_path / "result.json", output_path / "calls.jsonl", output_path / "summary.md"]
    if not force and any(path.exists() for path in existing):
        raise FileExistsError(f"Artefatos de smoke ja existem em {output_path}. Use --force para sobrescrever.")
    output_path.mkdir(parents=True, exist_ok=True)


def _write_artifacts(output_path: Path, result: dict[str, Any], calls: list[TimedCall]) -> None:
    (output_path / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    with (output_path / "calls.jsonl").open("w", encoding="utf-8") as handle:
        for call in calls:
            handle.write(json.dumps(call.__dict__, ensure_ascii=False, sort_keys=True) + "\n")
    (output_path / "summary.md").write_text(_summary_markdown(result), encoding="utf-8")


def _summary_markdown(result: dict[str, Any]) -> str:
    status = "OK" if result.get("success") else "FALHOU"
    errors = result.get("errors") or []
    lines = [
        f"# Smoke test MCP - {result.get('partner_id')}",
        "",
        f"- Resultado: {status}",
        f"- Servidor ativo: `{result.get('active_server') or 'nao identificado'}`",
        f"- Transporte: `{result.get('transport') or 'nao identificado'}`",
        f"- Disciplina: {result.get('discipline') or 'nao identificado'}",
        f"- Area: {result.get('area') or 'nao identificado'}",
        f"- Corpus hash: `{result.get('corpus_hash') or 'nao identificado'}`",
        f"- Query: `{result.get('query')}`",
        f"- Chunk retornado: `{result.get('returned_chunk_id') or 'nenhum'}`",
        f"- Tools disponiveis: `{', '.join(result.get('available_tools') or [])}`",
        "",
        "| Checagem | Resultado |",
        "| --- | --- |",
        f"| Tools obrigatorias presentes | {result.get('required_tools_present')} |",
        f"| list_topics | {result.get('list_topics_success')} |",
        f"| corpus_query | {result.get('corpus_query_success')} |",
        f"| get_chunk | {result.get('get_chunk_success')} |",
        f"| Round-trip | {result.get('round_trip_success')} |",
        f"| Metadados completos | {result.get('metadata_complete')} |",
    ]
    if errors:
        lines.extend(["", "## Erros", ""])
        for error in errors:
            lines.append(f"- `{error.get('type') or error.get('code')}`: {error.get('message') or error}")
    return "\n".join(lines) + "\n"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Smoke test generico para servidores MCP de conteudo.")
    parser.add_argument("--config", required=True, help="Caminho para configuracao MCP do tutor.")
    parser.add_argument("--partner-id", required=True, help="Identificador auditavel do parceiro.")
    parser.add_argument("--query", required=True, help="Consulta curta para corpus_query.")
    parser.add_argument("--output", required=True, help="Diretorio de saida dos artefatos.")
    parser.add_argument("--force", action="store_true", help="Sobrescreve artefatos existentes no diretorio de saida.")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    result = asyncio.run(
        run_smoke(
            config_path=args.config,
            partner_id=args.partner_id,
            query=args.query,
            output=args.output,
            force=args.force,
        )
    )
    print(f"smoke_test {args.partner_id} success={result['success']} output={args.output}")


if __name__ == "__main__":
    main()
