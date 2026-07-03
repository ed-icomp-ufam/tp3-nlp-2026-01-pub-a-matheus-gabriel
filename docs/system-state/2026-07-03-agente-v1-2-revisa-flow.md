# Estado do Sistema - agenteV1.2 tutor-revisa

Data: 2026-07-03
Branch: `agenteV1.2`

## Objetivo

Esta versão refina o fluxo de revisão ativa depois dos testes da agenteV1.1.
O foco foi remover respostas engessadas, evitar avaliação prematura, manter a
revisão pendente em esclarecimentos/dicas e impedir vazamento de detalhes
internos nas respostas ao aluno.

## Mudanças Implementadas

- A pergunta inicial de `tutor-revisa` agora retorna só `Pergunta:`.
- A pergunta inicial não cita fontes, não traz `Como responder:` e não avalia o
  aluno.
- Pedidos de dica durante revisão pendente usam `pending_review_action=hint` e
  retornam só `Dica:`.
- Mensagens como "não sei explicar" durante revisão pendente são tratadas como
  esclarecimento com `tutor-explica`, mantendo a revisão aberta.
- Mensagens como "me avalie: não sei responder" sem revisão pendente viram
  explicação, não avaliação.
- A revisão pendente salva `expected_points` junto das evidências no
  `review_state.evidence_json`, sem nova migração de schema.
- A avaliação compara a resposta do aluno com os critérios esperados salvos na
  revisão pendente.
- Resposta correta não recebe seção `O que faltou:` nem recomendação para tentar
  responder novamente.
- Avaliação com falsa lacuna, como dizer que faltou um termo presente na resposta
  do aluno, é rejeitada e substituída por fallback determinístico.
- Questão objetiva de simulado usa resposta determinística baseada na evidência
  recuperada, evitando justificativa inventada pelo LLM.
- Simulado explícito com revisão pendente não consome a revisão; ele usa
  `pending_review_action=new_request`.
- Linhas públicas de fonte agora mostram apenas `[S1] URL`; `chunk_id`, tópicos,
  MCP e corpus não aparecem na resposta ao aluno.
- A recusa segura passou de "corpus conectado" para "base de estudo conectada".

## Arquivos Alterados

- `agent/intent.py`: guardrails determinísticos para dica, não-sei e simulado
  explícito com revisão pendente.
- `agent/graph.py`: validação de formato, rejeição de falsas lacunas, simulado
  objetivo determinístico e fontes públicas sem metadados internos.
- `agent/prompts.py`: prompts e fallbacks de revisão com pergunta simples, dica,
  avaliação por critérios e recomendação diferente para resposta correta.
- `agent/memory.py`: `review_state.evidence_json` aceita payload com
  `evidence` e `expected_points`.
- `agent/rag.py`: citações públicas simplificadas e recusa segura sem "corpus".
- `skills/tutor-explica/SKILL.md` e `skills/tutor-revisa/SKILL.md`: contrato
  atualizado para a nova política de resposta.
- `evaluation/mock_interaction/revisa_flow_suite.py`: cobertura LLM do fluxo de
  revisão, incluindo dica, não-sei, nova solicitação, typo e simulado pendente.

## Politica Atual do tutor-revisa

Início de revisão:

```text
Pergunta:
...
```

Dica:

```text
Dica:
...
```

Avaliação de resposta:

```text
Avaliação:
...

Pontos corretos:
...

Recomendação de revisão:
...

Material para revisar:
[S1] ...
```

`Material para revisar:` aparece apenas quando existe URL real nas fontes
recuperadas. A pergunta inicial e a dica não citam fontes.

## Evidência de Teste

Relatório final com LM Studio:

- `docs/reports/revisa_flow_lmstudio_report_v1_2.md`
- `evaluation/mock_interaction/revisa_flow_lmstudio_report_v1_2.json` (JSON bruto local, ignorado pelo Git)

Configuração usada:

```text
TUTOR_USE_LLM=1
TUTOR_USE_INTENT_LLM=1
LLM_PROVIDER=lmstudio
LMSTUDIO_BASE_URL=http://localhost:1234/v1
LMSTUDIO_MODEL=qwen2.5-7b-instruct-mlx
```

Resultado final:

- 11 cenários;
- 19 turnos;
- todos passaram.

Buscas finais no relatório não encontraram:

- `MCP`;
- `Como responder`;
- `Lacunas percebidas`;
- `Ainda não avaliei`;
- `Limite da resposta`;
- falsas lacunas como `não mencionou`;
- justificativa errada de simulado como "evaporação é parte da etapa de
  escoamento superficial".

## Comandos Rodados

```bash
.venv/bin/python -m py_compile agent/*.py evaluation/mock_interaction/*.py evaluation/structural/*.py evaluation/content/*.py
.venv/bin/python evaluation/structural/intent_classifier_smoke.py
.venv/bin/python evaluation/content/revisa_smoke.py
TUTOR_USE_LLM=1 TUTOR_USE_INTENT_LLM=1 LLM_PROVIDER=lmstudio LMSTUDIO_BASE_URL="http://localhost:1234/v1" LMSTUDIO_API_KEY="lm-studio" LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx" REVISA_FLOW_REPORT=evaluation/mock_interaction/revisa_flow_lmstudio_report_v1_2.json REVISA_FLOW_MARKDOWN_REPORT=docs/reports/revisa_flow_lmstudio_report_v1_2.md .venv/bin/python evaluation/mock_interaction/revisa_flow_suite.py
```
