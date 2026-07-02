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
- O LLM real é o caminho padrão. Se ele responder com pequenos desvios de
  formato, o agente normaliza a saída preservando o texto do modelo.
- O fallback determinístico fica como último recurso, apenas quando o LLM está
  indisponível ou a saída continua inválida depois da normalização.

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

Rodar baseline com LLM real, que é o padrão:

```bash
python evaluation/mock_interaction/standard_interaction_suite.py
```

Rodar baseline determinístico, sem LLM:

```text
TUTOR_USE_LLM=0 python evaluation/mock_interaction/standard_interaction_suite.py
```

Saída esperada nos dois modos:

```text
standard_interaction_suite ok <caminho-do-relatório>
```

Rodar com LM Studio real e relatório separado:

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
- resultado: `passed: true`, `llm_enabled: true`;
- fallback determinístico: `deterministic_fallbacks: []`.

Observação importante: o LM Studio foi chamado. Quando o modelo usa markdown,
omite título literal ou lista fontes sem `[S1]`, o agente normaliza a resposta
e preserva o texto gerado. A validação real não deve depender de fallback
determinístico para casos cobertos pelo corpus.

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
- O LLM real é usado por padrão. Use `TUTOR_USE_LLM=0` apenas para teste
  determinístico sem modelo.
- O agente continua sem web search, scraping, fetch externo ou indexação própria.
