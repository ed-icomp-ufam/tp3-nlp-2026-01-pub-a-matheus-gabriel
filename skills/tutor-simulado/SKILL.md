---
name: tutor-simulado
description: Modo prova — responde questões objetivas ou discursivas com resposta direta, justificativa curta quando aplicável e fontes MCP citadas.
mandatory: true
mcp_tools: [corpus_query, get_chunk]
---

# tutor-simulado

Modo prova. Recebe uma questão de múltipla escolha ou discursiva e responde no
mesmo formato:
- múltipla escolha: **alternativa + justificativa curta**;
- discursiva: **resposta discursiva fechada**.

**Não explica antes da resposta nem oferece dicas**, salvo solicitação posterior
explícita do aluno.

## Gatilhos de ativação
- Comandos como `modo ENADE`, `simulado`, `responda como prova` e `questão
  discursiva`.
- Questões com alternativas detectadas por marcadores como `a)`, `b)` ou pela
  palavra `alternativa`.
- Esta skill só deve ser usada quando o aluno fornece uma questão para o tutor
  responder. Pedidos como `quero treinar`, `me faça uma pergunta` ou `1
  pergunta sobre isso` pertencem à `tutor-revisa`.

## Tools MCP utilizadas
- `corpus_query` — fundamentar a alternativa/resposta nas fontes do corpus.
- `get_chunk` — recuperar fonte específica para a justificativa.

## Política de citação
- A justificativa deve citar apenas fontes MCP recuperadas e selecionadas na
  resposta atual.
- Se o LLM real omitir citação ou usar formato levemente diferente, o agente
  normaliza a saída preservando o texto do modelo.

## Política de admissão de incerteza
- Se o corpus não cobre a questão, responder com a recusa segura em vez de
  fabricar justificativa.

## Política de recusa
- Permanecer no formato de prova; não transformar a resposta em aula, a menos
  que o aluno peça explicação depois.
- Se o pedido não trouxer uma questão respondível, não inventar alternativa nem
  gerar pergunta em `Alternativa:`; redirecionar para revisão ativa.

## Formato de saída
- Objetiva:
  `Alternativa: X`, `Justificativa curta: ...`, `Fontes: [S1] ...`.
- Discursiva:
  `Resposta: ...`, `Fontes: [S1] ...`.
