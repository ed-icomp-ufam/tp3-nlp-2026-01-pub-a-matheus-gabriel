"""Conversational CLI facade for the tutor."""

from __future__ import annotations

from agent.graph import build_graph
from agent.state import make_initial_state
from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore


class TutorLoop:
    def __init__(
        self,
        user_id: str = "aluno-default",
        *,
        client: ContentMCPClient | None = None,
        memory_store: MemoryStore | None = None,
    ) -> None:
        self.client = client or ContentMCPClient()
        self.memory_store = memory_store or MemoryStore()
        self.user_id = user_id
        self.session_id: str | None = None
        self.graph = build_graph(client=self.client, memory_store=self.memory_store)
        self.last_state: dict | None = None

    async def setup(self) -> None:
        """Conecta ao servidor de conteúdo e descobre os tópicos (config dinâmica)."""
        await self.client.connect()
        self.session_id = self.memory_store.start_session(self.user_id, active_server=self.client.active_server)

    async def handle(self, user_input: str) -> str:
        """Processa uma entrada do aluno e devolve a resposta do tutor."""
        self.client.clear_tool_calls()
        state = make_initial_state(self.user_id, user_input, self.session_id)
        final_state = await self.graph.ainvoke(state)
        self.last_state = final_state
        self.session_id = final_state.get("session_id", self.session_id)
        return final_state.get("answer", "")

    async def run(self) -> None:
        """REPL simples de linha de comando."""
        if self.session_id is None:
            await self.setup()
        print("Tutor pronto. (Ctrl-D para sair)")
        while True:
            try:
                user_input = input("você> ").strip()
            except EOFError:
                print()
                break
            if not user_input:
                continue
            resposta = await self.handle(user_input)
            print(f"tutor> {resposta}")
