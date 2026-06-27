---
name: tutor-revisa
description: (BÔNUS) Modo avaliativo — o tutor faz perguntas ao aluno a partir de um tópico da ementa, avalia a resposta, aponta lacunas e recomenda revisão.
mandatory: false
mcp_tools: [list_topics, corpus_query, get_chunk]
---

# tutor-revisa (bônus)

Modo avaliativo. O **tutor é quem pergunta**: a partir de um tópico da ementa,
formula perguntas ao aluno, avalia a resposta dada, aponta lacunas e recomenda
revisão. Skill plenamente funcional vale bônus (Seção 5).

## Gatilhos de ativação
- TODO(aluno): ex.: "me avalie", "quero revisar X", início de sessão de revisão.

## Tools MCP utilizadas (limitadas ao contrato da Seção 3.1)
- `list_topics` — escolher um tópico de revisão.
- `corpus_query` / `get_chunk` — gerar perguntas e avaliar respostas com base no corpus.

## Política de citação
- TODO(aluno): ao apontar lacunas, referenciar as fontes que sustentam a correção.

## Política de admissão de incerteza
- TODO(aluno): declarar quando não há base no corpus para avaliar uma resposta.

## Política de recusa
- TODO(aluno): manter-se no tópico/escopo da ementa retornada por `list_topics`.

## Avaliação da resposta do aluno
- TODO(aluno): definir como pontuar/diagnosticar a resposta e atualizar a memória
  (tópicos com baixa compreensão).
