"""Safe MCP content client facade."""

from __future__ import annotations

import json
import os
import shutil
import sys
from pathlib import Path
from typing import Any

from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_mcp_adapters.tools import load_mcp_tools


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

    def __init__(self, config_path: str | Path | None = None) -> None:
        self.config_path = Path(config_path or os.getenv("TUTOR_MCP_CONFIG", "agent/mcp_config.json"))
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
            await self.close()
            raise MCPContractError(
                f"Servidor MCP não expõe tools obrigatórias: {sorted(missing)}",
                tool="connect",
                server=self.active_server,
                detail={"available_tools": sorted(self._tool_names)},
            )

    async def close(self) -> None:
        """Close the persistent MCP stdio session, if one is open."""
        if self._session_context is not None:
            await self._session_context.__aexit__(None, None, None)
        self._session_context = None
        self._session = None
        self._tools = {}

    def clear_tool_calls(self) -> None:
        self.tool_calls.clear()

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
        data = json.loads(path.read_text(encoding="utf-8"))
        if data.get("contract_version") != "1.0":
            raise ValueError("agent/mcp_config.json deve declarar contract_version 1.0")
        if not data.get("servers"):
            raise ValueError("agent/mcp_config.json não define servidores MCP")
        return data

    def _active_server_name(self, config: dict[str, Any]) -> str:
        names = [server["name"] for server in config.get("servers", [])]
        active = config.get("active_server") or names[0]
        if active not in names:
            raise ValueError(f"active_server '{active}' não está em servers")
        return active

    def _server_connection(self, server: dict[str, Any]) -> dict[str, Any]:
        if server.get("transport") != "stdio":
            raise ValueError("A Trilha A espera transporte MCP stdio")
        command = server["command"]
        if command == "python" and shutil.which(command) is None:
            command = sys.executable
        cwd = server.get("cwd")
        if cwd:
            repo_root = self.config_path.resolve().parent.parent
            cwd = str((repo_root / cwd).resolve()) if not Path(cwd).is_absolute() else cwd
        return {
            "transport": "stdio",
            "command": command,
            "args": server.get("args", []),
            "cwd": cwd,
        }

    async def _call_allowed_tool(self, name: str, args: dict[str, Any]) -> dict[str, Any]:
        if name not in ALLOWED_TOOLS:
            raise MCPContractError(
                f"Tool MCP bloqueada pela allowlist: {name}",
                tool=name,
                server=self.active_server,
            )
        if self._session is None:
            await self.connect()
        if name not in self._tools:
            raise MCPContractError(
                f"Tool MCP não disponível no servidor ativo: {name}",
                tool=name,
                server=self.active_server,
                detail={"available_tools": sorted(self._tools)},
            )
        result = await self._tools[name].ainvoke(args)
        record = {
            "tool": name,
            "server": self.active_server,
            "args": self._safe_args(args),
        }
        try:
            data = self._decode_envelope(result, tool=name)
            record["ok"] = True
            return data
        except MCPContractError as exc:
            record["ok"] = False
            record["error"] = exc.detail
            raise
        finally:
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
                    "Resposta MCP não é JSON válido",
                    tool=tool,
                    server=self.active_server,
                    detail={"raw": payload[:500]},
                ) from exc
        if not isinstance(payload, dict) or "ok" not in payload:
            raise MCPContractError(
                "Resposta MCP não segue envelope {ok,data/error}",
                tool=tool,
                server=self.active_server,
                detail=payload,
            )
        if payload["ok"] is True:
            data = payload.get("data")
            if not isinstance(data, dict):
                raise MCPContractError(
                    "Envelope MCP de sucesso não contém data como objeto",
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
