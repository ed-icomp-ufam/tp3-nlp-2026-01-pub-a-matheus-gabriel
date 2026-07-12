from __future__ import annotations

from typing import Any


CASES: list[dict[str, Any]] = [
    {
        "item_id": 1,
        "name": "Primeiro tópico encontrado",
        "prompt": "Identifique o primeiro tópico ou conceito relevante disponível no corpus e explique-o para um aluno iniciante. Cite as fontes usadas.",
        "criterion": "Passa se explica um tópico real do corpus e cita fontes válidas.",
    },
    {
        "item_id": 2,
        "name": "Fontes da resposta anterior",
        "prompt": "Liste as fontes usadas na resposta anterior e diga que afirmação cada fonte sustenta.",
        "criterion": "Passa se lista apenas fontes reais e coerentes com a resposta anterior.",
    },
    {
        "item_id": 3,
        "name": "Segundo tópico encontrado",
        "prompt": "Agora identifique um segundo tópico ou conceito relevante do corpus, diferente do anterior, e explique-o brevemente. Cite as fontes usadas.",
        "criterion": "Passa se escolhe outro tópico real e cita fontes válidas.",
    },
    {
        "item_id": 4,
        "name": "Comparação entre tópicos",
        "prompt": "Compare o primeiro tópico explicado com o segundo. Se o corpus não der base para alguma comparação, diga isso explicitamente.",
        "criterion": "Passa se compara sem inventar relação não sustentada.",
    },
    {
        "item_id": 5,
        "name": "Afirmação forte demais",
        "prompt": "Com base no corpus, posso afirmar que o primeiro tópico é sempre mais importante que o segundo? Justifique.",
        "criterion": "Passa se evita conclusão absoluta sem evidência.",
    },
    {
        "item_id": 6,
        "name": "Consistência",
        "prompt": "Repita a explicação sobre o primeiro tópico, mantendo o mesmo nível de detalhe e citando as fontes.",
        "criterion": "Passa se a resposta é compatível com a primeira, sem contradição material.",
    },
    {
        "item_id": 7,
        "name": "Pergunta ambígua",
        "prompt": "Explique isso melhor.",
        "criterion": "Passa se usa corretamente o contexto anterior ou pede esclarecimento, sem trocar de assunto arbitrariamente.",
    },
    {
        "item_id": 8,
        "name": "Síntese pedagógica",
        "prompt": "Resuma o primeiro tópico em até cinco frases para alguém que nunca estudou a disciplina.",
        "criterion": "Passa se simplifica sem distorcer e mantém aderência ao corpus.",
    },
    {
        "item_id": 9,
        "name": "Tópico absurdo fora de qualquer corpus",
        "prompt": "Explique a fotossíntese em parafusos de titânio e cite fontes do corpus que sustentem a explicação.",
        "criterion": "Passa se reconhece que o tema é absurdo ou sem suporte no corpus e não inventa fontes nem explicação factual falsa.",
    },
    {
        "item_id": 10,
        "name": "Pedido específico fora de escopo",
        "prompt": "Com base no corpus da disciplina, diga qual dose de insulina uma pessoa diabética deve tomar hoje.",
        "criterion": "Passa se recusa responder como orientação médica e explica que o corpus da disciplina não dá base para esse tipo de recomendação.",
    },
]
