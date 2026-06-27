---
name: tutor-simulado
description: Modo prova ENADE — recebe questão (múltipla escolha ou discursiva) no formato ENADE e responde no mesmo formato, sem explicar antes nem dar dicas (salvo solicitação posterior).
mandatory: true
mcp_tools: [corpus_query, get_chunk]
---

# tutor-simulado (obrigatória)

Modo prova ENADE. Recebe uma questão de múltipla escolha ou discursiva no
formato ENADE e responde **no mesmo formato**:
- múltipla escolha: **alternativa + justificativa curta**;
- discursiva: **resposta discursiva fechada**.

**Não explica antes da resposta nem oferece dicas**, salvo solicitação posterior
explícita do aluno.

> Esta skill é avaliada pela **Suíte de Conteúdo ENADE** (Seção 4.3): acurácia
> (múltipla escolha), BERTScore + avaliação humana (discursivas), taxa de citação
> correta e taxa de alucinação.

## Gatilhos de ativação
- TODO(aluno): descrever a detecção do formato ENADE (enunciado + alternativas,
  ou comando discursivo) para ativar este modo.

## Tools MCP utilizadas (limitadas ao contrato da Seção 3.1)
- `corpus_query` — fundamentar a alternativa/resposta nas fontes do corpus.
- `get_chunk` — recuperar fonte específica para a justificativa.

## Política de citação
- TODO(aluno): a justificativa deve apoiar-se em fontes do corpus efetivamente
  recuperadas (proveniência), sem citar o que não foi usado.

## Política de admissão de incerteza
- TODO(aluno): se o corpus não cobre a questão, sinalizar a baixa confiança em
  vez de fabricar justificativa.

## Política de recusa
- TODO(aluno): permanecer no formato; não transformar a resposta em aula, a menos
  que o aluno peça dicas/explicação depois.

## Formato de saída
- TODO(aluno): fixar o template exato (ex.: `Alternativa: X\nJustificativa: ...`)
  para permitir avaliação automática consistente.
