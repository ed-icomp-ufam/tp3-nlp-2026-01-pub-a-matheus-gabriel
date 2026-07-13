"""Safe MCP content client facade."""

from __future__ import annotations

import json
import os
import shutil
import sys
import time
from pathlib import Path
from typing import Any

try:
    from langchain_mcp_adapters.client import MultiServerMCPClient
    from langchain_mcp_adapters.tools import load_mcp_tools
except ModuleNotFoundError:
    MultiServerMCPClient = None  # type: ignore[assignment]
    load_mcp_tools = None  # type: ignore[assignment]


ALLOWED_TOOLS = frozenset({"list_topics", "corpus_query", "get_chunk"})


class MCPContractError(RuntimeError):
    """Raised when an MCP tool returns an error envelope or invalid payload."""

    def __init__(self, message: str, *, tool: str, server: str, detail: Any | None = None) -> None:
        super().__init__(message)
        self.tool = tool
        self.server = server
        self.detail = detail


class ContentMCPClient:
    """Facade exposing only the content-contract MCP tools."""

    def __init__(self, config_path: str | Path = "agent/mcp_config.json") -> None:
        self.config_path = Path(os.getenv("TUTOR_MCP_CONFIG") or config_path)
        self.config: dict[str, Any] = {}
        self.active_server = ""
        self._client: MultiServerMCPClient | None = None
        self._session_context: Any | None = None
        self._session: Any | None = None
        self._tools: dict[str, Any] = {}
        self._tool_names: set[str] = set()
        self.tool_calls: list[dict[str, Any]] = []

    async def connect(self) -> None:
        if self._session is not None:
            return
        if MultiServerMCPClient is None or load_mcp_tools is None:
            raise RuntimeError(
                "Dependencias MCP ausentes. Instale requirements.txt antes de conectar a servidores MCP."
            )
        self.config = self._load_config()
        self.active_server = self._active_server_name(self.config)
        connections = {
            server["name"]: self._server_connection(server)
            for server in self.config.get("servers", [])
        }
        self._client = MultiServerMCPClient(connections)
        self._session_context = self._client.session(self.active_server)
        try:
            self._session = await self._session_context.__aenter__()
            tools = await load_mcp_tools(self._session)
        except Exception:
            await self.close()
            raise
        self._tools = {tool.name: tool for tool in tools}
        self._tool_names = set(self._tools)
        missing = ALLOWED_TOOLS - self._tool_names
        if missing:
            available_tools = sorted(self._tool_names)
            await self.close()
            raise MCPContractError(
                f"Servidor MCP nao expoe tools obrigatorias: {sorted(missing)}",
                tool="connect",
                server=self.active_server,
                detail={"available_tools": available_tools},
            )

    async def close(self) -> None:
        """Close the persistent MCP stdio session, if one is open."""
        if self._session_context is not None:
            await self._session_context.__aexit__(None, None, None)
        self._session_context = None
        self._session = None
        self._tools = {}
        self._tool_names = set()
        self._client = None

    def clear_tool_calls(self) -> None:
        self.tool_calls.clear()

    @property
    def available_tools(self) -> list[str]:
        return sorted(self._tool_names)

    async def list_topics(self) -> dict[str, Any]:
        return await self._call_allowed_tool("list_topics", {})

    async def corpus_query(
        self,
        query: str,
        k: int = 5,
        filters: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        return await self._call_allowed_tool("corpus_query", {"query": query, "k": k, "filters": filters})

    async def get_chunk(self, chunk_id: str) -> dict[str, Any]:
        return await self._call_allowed_tool("get_chunk", {"chunk_id": chunk_id})

    def _load_config(self) -> dict[str, Any]:
        path = self.config_path
        if not path.exists() and path.name == "mcp_config.json":
            fallback = path.with_name("mcp_config.example.json")
            if fallback.exists():
                path = fallback
        if not path.exists():
            raise FileNotFoundError(f"Configuracao MCP nao encontrada: {path}")
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ValueError(f"Configuracao MCP nao e JSON valido: {path}") from exc
        if not isinstance(data, dict):
            raise ValueError(f"Configuracao MCP deve ser um objeto JSON: {path}")
        if data.get("contract_version") != "1.0":
            raise ValueError(f"{path} deve declarar contract_version 1.0")
        servers = data.get("servers")
        if not servers:
            raise ValueError(f"{path} nao define servidores MCP")
        if not isinstance(servers, list):
            raise ValueError(f"{path} deve definir servers como lista")
        self.config_path = path
        return data

    def _active_server_name(self, config: dict[str, Any]) -> str:
        names = [server.get("name") for server in config.get("servers", []) if isinstance(server, dict)]
        active = config.get("active_server")
        if not active:
            raise ValueError("Configuracao MCP deve definir active_server")
        if active not in names:
            raise ValueError(f"active_server '{active}' nao esta em servers")
        return active

    def _server_connection(self, server: dict[str, Any]) -> dict[str, Any]:
        name = server.get("name", "<sem nome>")
        if server.get("transport") != "stdio":
            raise ValueError(f"Servidor MCP '{name}' usa transporte nao suportado: {server.get('transport')!r}. Use 'stdio'.")
        command = server.get("command")
        if not command:
            raise ValueError(f"Servidor MCP '{name}' nao define command")
        args = server.get("args", [])
        if not isinstance(args, list):
            raise ValueError(f"Servidor MCP '{name}' deve definir args como lista")
        if command == "python" and shutil.which(command) is None:
            command = sys.executable
        cwd = server.get("cwd")
        if cwd:
            base_dir = self._relative_cwd_base()
            cwd = str((base_dir / cwd).resolve()) if not Path(cwd).is_absolute() else cwd
            if not Path(cwd).exists():
                raise FileNotFoundError(f"cwd do servidor MCP '{name}' nao existe: {cwd}")
        env = server.get("env", {})
        if env is None:
            env = {}
        if not isinstance(env, dict):
            raise ValueError(f"Servidor MCP '{name}' deve definir env como objeto")
        merged_env = dict(os.environ)
        merged_env.update({str(key): str(value) for key, value in env.items()})
        return {
            "transport": "stdio",
            "command": command,
            "args": args,
            "cwd": cwd,
            "env": merged_env,
        }

    def _relative_cwd_base(self) -> Path:
        resolved = self.config_path.resolve()
        if resolved.parent.name == "agent":
            return resolved.parent.parent
        return resolved.parent

    async def _call_allowed_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name not in ALLOWED_TOOLS:
            raise MCPContractError(
                f"Tool MCP bloqueada pela allowlist: {name}",
                tool=name,
                server=self.active_server,
            )
        if self._session is None:
            await self.connect()
        started = time.perf_counter()
        record = {
            "tool": name,
            "server": self.active_server,
            "args": self._safe_args(args),
        }
        if name not in self._tools:
            raise MCPContractError(
                f"Tool MCP nao disponivel no servidor ativo: {name}",
                tool=name,
                server=self.active_server,
                detail={"available_tools": sorted(self._tools)},
            )
        result = await self._tools[name].ainvoke(args)
        try:
            data = self._decode_envelope(result, tool=name)
            record["ok"] = True
            return data
        except MCPContractError as exc:
            record["ok"] = False
            record["error"] = exc.detail
            raise
        finally:
            record["latency_ms"] = int((time.perf_counter() - started) * 1000)
            self.tool_calls.append(record)

    def _decode_envelope(self, result: Any, *, tool: str) -> dict[str, Any]:
        payload = result
        if isinstance(result, list):
            text_parts = [item.get("text", "") for item in result if isinstance(item, dict) and item.get("type") == "text"]
            payload = "\n".join(text_parts).strip()
        if isinstance(payload, str):
            try:
                payload = json.loads(payload)
            except json.JSONDecodeError as exc:
                raise MCPContractError(
                    "Resposta MCP nao e JSON valido",
                    tool=tool,
                    server=self.active_server,
                    detail={"raw": payload[:500]},
                ) from exc
        if not isinstance(payload, dict) or "ok" not in payload:
            raise MCPContractError(
                "Resposta MCP nao segue envelope {ok,data/error}",
                tool=tool,
                server=self.active_server,
                detail=payload,
            )
        if payload["ok"] is True:
            data = payload.get("data")
            if not isinstance(data, dict):
                raise MCPContractError(
                    "Envelope MCP de sucesso nao contem data como objeto",
                    tool=tool,
                    server=self.active_server,
                    detail=payload,
                )
            return data
        error = payload.get("error", {})
        message = error.get("message", "Erro MCP sem mensagem") if isinstance(error, dict) else str(error)
        raise MCPContractError(message, tool=tool, server=self.active_server, detail=error)

    def _safe_args(self, args: dict[str, Any]) -> dict[str, Any]:
        safe = dict(args)
        if "query" in safe and isinstance(safe["query"], str):
            safe["query"] = safe["query"][:240]
        return safe
