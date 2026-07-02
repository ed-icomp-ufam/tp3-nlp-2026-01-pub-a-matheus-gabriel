# Baseline da Trilha A

Este arquivo registra o ponto seguro atual do agente contra o mock do kit de
compatibilidade. Fase 2 e relatório final ficam fora deste baseline.

## O que foi ajustado

- Saudações simples como `Oi!` não passam mais pelo RAG e não geram recusa.
  O agente responde de forma curta e mostra disciplina/tópicos disponíveis.
- Perguntas de escopo como `Quais tópicos você cobre?` usam `list_topics` e
  listam os tópicos do servidor MCP.
- O pedido `Liste as fontes da resposta anterior` lê `answer_sources` no SQLite
  e devolve exatamente as fontes persistidas da última resposta citada.
- O reranking passou a favorecer chunks cujo tópico bate com a pergunta do
  aluno. Exemplo: `Explique precipitação` agora seleciona `chunk-0003` antes de
  chunks que só mencionam precipitação lateralmente.
- O fluxo principal agora valida os chunks selecionados com `get_chunk`, além
  de usar `list_topics` e `corpus_query`.
- Quando `TUTOR_USE_LLM=1`, o LLM real é chamado. Se ele responder sem citação
  MCP válida ou fora do formato obrigatório, o agente troca para a resposta
  determinística citada e registra o motivo em `errors`.

## Conteúdo do mock usado como referência

Servidor: `../kit-compatibilidade-tp3/agente_conteudo_mock`

- Disciplina: `Fundamentos de Hidrologia`
- Área: `Engenharia Ambiental`
- Tópicos:
  - `ciclo-hidrologico`
  - `precipitacao`
  - `bacias-hidrograficas`
- Chunks principais:
  - `chunk-0001`: ciclo hidrológico
  - `chunk-0002`: evapotranspiração
  - `chunk-0003`: precipitação
  - `chunk-0004`: pluviometria
  - `chunk-0005`: bacia hidrográfica
  - `chunk-0006`: tempo de concentração

## Suíte padronizada

Arquivo:

```bash
evaluation/mock_interaction/standard_interaction_suite.py
```

Ela cobre:

- saudação;
- pergunta sobre escopo;
- explicação com citação;
- listagem de fontes da resposta anterior;
- recusa fora do corpus;
- simulado objetivo;
- revisão ativa;
- avaliação de resposta em revisão.

Rodar baseline determinístico:

```bash
python evaluation/mock_interaction/standard_interaction_suite.py
```

Saída validada:

```text
standard_interaction_suite ok evaluation/mock_interaction/standard_interaction_report.json
```

Rodar com LM Studio real:

```bash
TUTOR_USE_LLM=1 \
LLM_PROVIDER=lmstudio \
LMSTUDIO_BASE_URL="http://localhost:1234/v1" \
LMSTUDIO_API_KEY="lm-studio" \
LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx" \
MOCK_INTERACTION_REPORT="evaluation/mock_interaction/lmstudio_interaction_report.json" \
TUTOR_LOG_PATH="evaluation/mock_interaction/lmstudio_interaction_report.jsonl" \
python evaluation/mock_interaction/standard_interaction_suite.py
```

Validação real executada em 2026-07-02:

- LM Studio respondeu em `http://localhost:1234/v1/models`;
- modelo usado: `qwen2.5-7b-instruct-mlx`;
- relatório: `evaluation/mock_interaction/lmstudio_interaction_report.json`;
- resultado: `passed: true`, `llm_enabled: true`.

Observação importante: o LM Studio foi chamado, mas em alguns casos o modelo
não seguiu formato/citação. O agente detectou isso e usou fallback
determinístico citado. Casos com fallback na validação real:

- `explica_precipitacao`: formato obrigatório não seguido;
- `simulado_objetiva`: formato obrigatório não seguido;
- `revisa_pergunta`: ausência de citação MCP válida;
- `revisa_avalia`: ausência de citação MCP válida.

Isso é esperado para o baseline: a saída final do agente fica correta mesmo
quando a geração livre do LLM viola o contrato.

## Comandos adicionais de validação

```bash
python evaluation/structural/run_structural_eval.py
python evaluation/structural/memory_smoke.py
python evaluation/structural/memory_influence_smoke.py
python evaluation/structural/corpus_hash_smoke.py
python evaluation/structural/reproducibility_smoke.py
python evaluation/content/simulado_smoke.py
python evaluation/content/revisa_smoke.py
python evaluation/mock_integration/mcp_client_smoke.py
```

Contrato MCP do kit:

```bash
( cd ../kit-compatibilidade-tp3 && \
  ../trabalho-pr-tico-3-nlp-2026-01-trilha-a-matheus-henrique-e-gabriel-rafael/.venv/bin/python \
  -m check_contract \
  --json ../trabalho-pr-tico-3-nlp-2026-01-trilha-a-matheus-henrique-e-gabriel-rafael/evaluation/contract/report.json )
```

## Limites atuais

- O baseline é contra o mock do kit, não contra agentes reais da Trilha B.
- O LLM real é usado somente com `TUTOR_USE_LLM=1`; sem isso, o agente usa a
  resposta determinística para manter as suítes reprodutíveis.
- O agente continua sem web search, scraping, fetch externo ou indexação própria.
