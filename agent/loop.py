"""Loop conversacional do tutor (stub).

Orquestra: entrada do aluno -> recuperação via MCP (contrato) -> seleção de
skill -> geração pelo modelo base com **citação obrigatória das fontes** ->
atualização da memória. Admite incerteza explicitamente quando o corpus não
suporta a resposta; recusa perguntas claramente fora de escopo.

TODO(aluno): implementar a orquestração real, o carregamento das skills e a
chamada ao modelo base (decodificação determinística: temperature=0, greedy).
"""

from __future__ import annotations

from agent.mcp_client import ContentMCPClient
from agent.memory import MemoryStore


class TutorLoop:
    def __init__(self, user_id: str = "aluno-default") -> None:
        self.client = ContentMCPClient()
        self.memory_store = MemoryStore()
        self.user_id = user_id

    async def setup(self) -> None:
        """Conecta ao servidor de conteúdo e descobre os tópicos (config dinâmica)."""
        await self.client.connect()
        # topics = await self.client.list_topics()
        # TODO(aluno): ajustar comportamento à disciplina/área retornada.

    async def handle(self, user_input: str) -> str:
        """Processa uma entrada do aluno e devolve a resposta do tutor."""
        # TODO(aluno):
        #   1) recuperar evidências relevantes via corpus_query (+ reranking opcional);
        #   2) selecionar a skill (tutor-explica / tutor-simulado / tutor-revisa);
        #   3) gerar resposta citando as fontes retornadas; admitir incerteza;
        #   4) atualizar a memória do aluno.
        raise NotImplementedError

    async def run(self) -> None:
        """REPL simples de linha de comando."""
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
