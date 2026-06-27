"""Memória do aluno-usuário (stub).

Estado interno persistente por aluno-usuário (JSON ou SQLite): histórico de
interações, dúvidas frequentes, tópicos com baixa compreensão aparente e nível
pedagógico adotado. A memória DEVE influenciar a geração em interações futuras.
Documente o formato escolhido no relatório.

TODO(aluno): escolher e implementar a persistência (JSON simples ou SQLite).
"""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path


@dataclass
class StudentMemory:
    user_id: str
    pedagogical_level: str = "indefinido"          # ex.: iniciante/intermediário/avançado
    interactions: list[dict] = field(default_factory=list)
    frequent_doubts: list[str] = field(default_factory=list)
    low_comprehension_topics: list[str] = field(default_factory=list)

    # TODO(aluno): adicionar campos que o seu tutor realmente usa na geração.


class MemoryStore:
    """Persistência simples por aluno-usuário. Troque por SQLite se preferir."""

    def __init__(self, base_dir: str = "data/memory") -> None:
        self.base = Path(base_dir)
        self.base.mkdir(parents=True, exist_ok=True)

    def _path(self, user_id: str) -> Path:
        return self.base / f"{user_id}.json"

    def load(self, user_id: str) -> StudentMemory:
        path = self._path(user_id)
        if path.exists():
            return StudentMemory(**json.loads(path.read_text(encoding="utf-8")))
        return StudentMemory(user_id=user_id)

    def save(self, memory: StudentMemory) -> None:
        self._path(memory.user_id).write_text(
            json.dumps(asdict(memory), ensure_ascii=False, indent=2), encoding="utf-8"
        )

    # TODO(aluno): métodos para atualizar a memória após cada interação e para
    # injetar o estado relevante no prompt da próxima resposta.
