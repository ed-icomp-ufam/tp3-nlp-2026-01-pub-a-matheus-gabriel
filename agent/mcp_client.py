"""Cliente MCP de conteúdo do tutor (stub).

Conecta-se a um ou mais servidores MCP de conteúdo (o mock na Fase 1; agentes
reais na Fase 2) e expõe as três tools do contrato (Seção 3.1) ao restante do
agente. NÃO pode invocar coleta externa — apenas o contrato read-only.

TODO(aluno): implementar a conexão real via mcp.client.stdio e a descoberta
dinâmica de tópicos. Mantenha a configuração de servidores em
`agent/mcp_config.json` (versionada), não hard-coded.
"""

from __future__ import annotations

from typing import Any


class ContentMCPClient:
    """Fachada sobre uma sessão MCP com um servidor de conteúdo."""

    def __init__(self, config_path: str = "agent/mcp_config.json") -> None:
        # TODO(aluno): carregar a lista de servidores do config (comando stdio).
        self.config_path = config_path

    async def connect(self) -> None:
        """Abre a sessão MCP (stdio) com o servidor de conteúdo configurado."""
        # TODO(aluno): usar mcp.client.stdio.stdio_client + ClientSession.initialize().
        raise NotImplementedError

    async def list_topics(self) -> dict[str, Any]:
        """Descobre os tópicos cobertos e o estado por tópico (configuração dinâmica)."""
        # TODO(aluno): chamar a tool list_topics e devolver o envelope decodificado.
        raise NotImplementedError

    async def corpus_query(self, query: str, k: int = 5, filters: dict | None = None) -> dict[str, Any]:
        """Recupera os k chunks mais relevantes, com proveniência completa."""
        # TODO(aluno): chamar corpus_query; aplicar reranking no cliente se desejar (justificar no relatório).
        raise NotImplementedError

    async def get_chunk(self, chunk_id: str) -> dict[str, Any]:
        """Recupera um chunk específico por id."""
        # TODO(aluno): chamar get_chunk.
        raise NotImplementedError
