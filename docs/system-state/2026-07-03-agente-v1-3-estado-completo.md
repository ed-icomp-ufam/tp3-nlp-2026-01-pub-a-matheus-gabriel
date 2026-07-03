# Estado Completo do Agente - agentV1.3

Data: 2026-07-03
Branch: `agentV1.3`

Este documento descreve o estado atual do agente tutor na versão 1.3. Ele foi
derivado do documento base `Trilha A com LangGraph, MCP Adapter, LM Studio e
SQLite.md`, mas atualizado para refletir a implementação real depois das
sprints de memória de sessão, intenção, revisão ativa, dicas parciais e
sanitização dos artefatos de avaliação.

## 1. Visão Geral

O agente é um tutor acadêmico agnóstico de domínio. Ele não embute conteúdo de
disciplina no código e não faz web search, scraping, fetch externo ou indexação
própria. Todo conhecimento acadêmico vem de um servidor MCP de conteúdo usando
somente:

```text
list_topics
corpus_query
get_chunk
```

A entrada oficial continua sendo:

```bash
python -m agent
```

O comportamento normal usa LLM real por endpoint OpenAI-compatible. O modo
determinístico existe como fallback e para testes estruturais.

## 2. Stack

```text
LangGraph
LangChain MCP Adapters
ChatOpenAI
LM Studio ou NVIDIA API
SQLite
JSONL logs
python-dotenv
```

SQLite usa a biblioteca padrão do Python.

## 3. Organização do Projeto

```text
agent/        grafo, loop, RAG manual, LLM, intenção, memória e cliente MCP
skills/       contratos das skills tutor-explica, tutor-simulado e tutor-revisa
evaluation/   scripts de avaliação e configs pequenas
docs/         snapshots de estado e relatórios curados
manifest.json manifesto do componente
CHECKLIST.md  mapa requisito -> evidência
```

Outputs brutos de avaliação (`.json`, `.jsonl` e relatórios temporários em
`evaluation/`) são ignorados pelo Git. Relatórios curados em Markdown ficam em:

```text
docs/reports/
```

## 4. Configuração de LLM

Variáveis principais:

```bash
export TUTOR_USE_LLM="1"
export LLM_PROVIDER="lmstudio"
```

LM Studio:

```bash
export LMSTUDIO_BASE_URL="http://localhost:1234/v1"
export LMSTUDIO_API_KEY="lm-studio"
export LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx"
```

NVIDIA API:

```bash
export LLM_PROVIDER="nvidia"
export NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1"
export NVIDIA_API_KEY="<sua-chave>"
export NVIDIA_MODEL="meta/llama-3.1-8b-instruct"
```

O cliente usa `ChatOpenAI`, `temperature=0` e endpoint OpenAI-compatible. Para
desligar apenas o classificador LLM de intenção:

```bash
export TUTOR_USE_INTENT_LLM="0"
```

Para desligar o LLM real do tutor:

```bash
export TUTOR_USE_LLM="0"
```

## 5. Configuração MCP

O cliente lê:

```text
agent/mcp_config.json
```

Se o arquivo local não existir, usa:

```text
agent/mcp_config.example.json
```

O mock atual aponta para `../kit-compatibilidade-tp3` e executa
`python -m agente_conteudo_mock` por `stdio`. Disciplina, área, tópicos e
`corpus_hash` são descobertos em tempo de execução por `list_topics`.

## 6. Estado Compartilhado do Grafo

`TutorState` atual:

```python
{
    "user_id": str,
    "session_id": str | None,
    "user_input": str,
    "skill": str,
    "intent": str,
    "intent_source": str,
    "memory": dict,
    "session_context": dict,
    "topic_context": dict,
    "topic_hint": str,
    "pending_review": dict | None,
    "pending_review_action": str,
    "normalized_input": str,
    "input_corrections": list[str],
    "topics": dict,
    "discipline": str | None,
    "active_server": str | None,
    "queries": list[str],
    "chunks": list[dict],
    "selected_evidence": list[dict],
    "prompt": list[dict],
    "answer": str,
    "citations": list[dict],
    "corpus_hash": str | None,
    "errors": list[str],
    "tool_calls": list[dict],
    "model": dict,
    "temperature": int,
    "started_at": str,
    "latency_ms": int,
    "memory_signals_used": list[str],
    "seed": int | None,
}
```

Campos importantes adicionados depois da primeira versão:

- `intent` e `intent_source`: intenção classificada por LLM ou fallback.
- `session_context`: histórico curto, fontes anteriores, último tópico e revisão pendente.
- `topic_context`: tópico canônico resolvido, correções e query expandida.
- `pending_review` e `pending_review_action`: controle da revisão ativa.
- `normalized_input` e `input_corrections`: entrada normalizada e correções fuzzy.

## 7. Fluxo LangGraph

Ordem real dos nós:

```text
init_turn
  -> discover_topics
  -> load_memory
  -> build_session_context
  -> route_skill
  -> plan_query
  -> retrieve_evidence
  -> rerank_evidence
  -> build_prompt
  -> generate_answer
  -> validate_citations
  -> update_memory
  -> write_logs
```

### `discover_topics`

Chama `list_topics` e salva disciplina, tópicos, servidor ativo e `corpus_hash`.

### `load_memory`

Carrega contexto SQLite do aluno:

```text
topic_mastery
frequent_doubts
recent_messages
pending_review
```

### `build_session_context`

Deriva contexto conversacional curto:

```text
recent_messages
last_sources
last_topic
pending_review
```

Esse contexto entra no prompt e também influencia resolução de tópico e revisão.

### `route_skill`

Usa `agent/intent.py`. Quando `TUTOR_USE_INTENT_LLM` permite, chama o mesmo LLM
configurado para o tutor e exige JSON. Se o LLM falhar, retornar JSON inválido
ou contrariar guardrails centrais, usa fallback determinístico.

Saída validada:

```text
skill
intent
topic_hint
normalized_query
confidence
pending_review_action
intent_source
```

`pending_review_action` pode ser:

```text
answer
clarification
hint
new_request
cancel
none
```

### `plan_query`

Resolve tópico com `resolve_topic_context`, usando:

- entrada original e normalizada;
- `topic_hint` do classificador;
- revisão pendente quando a ação é `answer`, `clarification` ou `hint`;
- último tópico da sessão para referências vagas;
- fuzzy matching contra os tópicos retornados por `list_topics`.

Depois monta queries com entrada original, normalizada, query expandida, tópico
canônico e palavras-chave.

### `retrieve_evidence` e `rerank_evidence`

`corpus_query` roda para até cinco queries. Os chunks são deduplicados,
ranqueados localmente, filtrados pelo tópico resolvido e verificados com
`get_chunk`. Se a evidência não for suficiente, a seleção fica vazia.

### `build_prompt`

Cria fontes locais `[S1]`, `[S2]`, `[S3]` com `assign_source_ids` e monta prompt
específico para a skill. Para `tutor-revisa`, usa no máximo duas evidências.

### `generate_answer`

Casos administrativos respondem sem RAG:

```text
saudação
escopo
fontes anteriores
cancelamento de revisão
```

Pedidos de dica em revisão pendente usam resposta determinística, mesmo com LLM
ativo. Isso evita que o modelo entregue a resposta completa ou repita a
pergunta. Se não há evidência suficiente para conteúdo, retorna a recusa segura:

```text
Não encontrei evidência suficiente na base de estudo conectada para responder com segurança.
```

### `validate_citations`

Valida formato, fontes e vazamento de termos internos. Para dica, rejeita
respostas que:

- citem fontes;
- incluam `Pergunta:`, `Avaliação:` ou material de revisão;
- repitam a pergunta pendente;
- usem a frase genérica `Pense nos termos centrais da pergunta`.

### `update_memory`

Persiste mensagens, fontes e sinais pedagógicos. `topic_mastery` e
`frequent_doubts` só são atualizados quando há avaliação real de resposta de
revisão, não em pergunta inicial, dica, esclarecimento, cancelamento ou fontes.

### `write_logs`

Escreve JSONL append-only. O caminho padrão é:

```text
evaluation/structural/tutor_runs.jsonl
```

Pode ser alterado por:

```bash
export TUTOR_LOG_PATH="<caminho>.jsonl"
```

Esse arquivo é output local ignorado pelo Git.

## 8. Memória SQLite

Banco padrão:

```text
data/memory/tutor_memory.sqlite
```

Tabelas:

```text
students
sessions
messages
topic_mastery
frequent_doubts
answer_sources
review_state
```

`review_state` guarda uma revisão ativa por sessão:

```text
session_id
user_id
topic
question
evidence_json
status
created_at
updated_at
```

O campo `evidence_json` guarda um payload com:

```json
{
  "evidence": [],
  "expected_points": []
}
```

Ciclo de vida:

1. Pedido de revisão cria `review_state.status=pending`.
2. Pedido de dica mantém `pending`.
3. Pedido de esclarecimento usa `tutor-explica` e mantém `pending`.
4. Resposta do aluno usa `tutor-revisa`, avalia e marca `completed`.
5. Nova revisão substitui a pendência por outra pergunta.
6. Cancelamento marca `cancelled`.

## 9. RAG Manual e Robustez a Typos

O agente não cria índice local. Ele planeja queries e chama MCP a cada turno.

Robustez atual:

- normalização de acentos e caixa;
- fuzzy matching via `difflib.SequenceMatcher`;
- expansão conceitual geral para palavras como `rodando`, `circular`,
  `circula`, `volta` e `contínuo`;
- correção de tópicos por similaridade contra `list_topics`;
- preservação do tópico de revisão pendente para respostas, dicas e
  esclarecimentos.

Não há aliases fixos de Hidrologia no código.

## 10. Skills

### `tutor-explica`

Formato:

```text
Resposta curta:
...

Explicação:
...

Exemplo:
...

Fontes:
[S1] ...
```

`Limite da resposta:` não aparece em respostas normais. Incerteza só é
informada em linguagem natural quando a cobertura da evidência for parcial ou
insuficiente.

### `tutor-simulado`

Múltipla escolha:

```text
Alternativa: ...

Justificativa curta:
...

Fontes:
[S1] ...
```

Discursiva:

```text
Resposta:
...

Fontes:
[S1] ...
```

Quando há revisão pendente, simulado explícito usa
`pending_review_action=new_request` e não consome a revisão.

### `tutor-revisa`

Início de revisão:

```text
Pergunta:
...
```

A pergunta inicial não cita fontes, não diz como responder, não dá dica e não
mostra resposta esperada.

Dica:

```text
Dica:
Comece pela ideia de ... Depois conecte isso a ... e ..., sem tentar listar tudo de uma vez.
```

A dica usa `expected_points` da revisão pendente como pistas parciais. Ela não
repete a pergunta, não lista todos os critérios, não cita fontes e não entrega a
resposta-modelo.

Avaliação:

```text
Avaliação:
...

O que você acertou:
...

O que ajustar:
...

Resposta esperada:
...

Próximo passo:
...

Material para revisar:
[S1] ...
```

`O que ajustar:` só aparece quando há lacuna central. `Material para revisar:`
usa apenas URLs reais das fontes recuperadas.

## 11. Política de Citações

As fontes públicas aparecem como:

```text
[S1] https://...
```

A resposta ao aluno não expõe `chunk_id`, `corpus`, `MCP`, `get_chunk`,
`corpus_query`, `evaluator_score` ou metadados internos. O histórico de sessão
pode orientar tom e continuidade, mas nunca é fonte factual.

## 12. Conteúdo do Mock Atual

Disciplina descoberta no mock:

```text
Fundamentos de Hidrologia
```

Tópicos:

```text
Ciclo Hidrológico
Precipitação
Bacias Hidrográficas
```

O código do agente continua agnóstico; esses nomes entram apenas porque o mock
os retorna via `list_topics`.

## 13. Avaliação e Relatórios

Scripts estruturais e de interação:

```text
evaluation/structural/
evaluation/content/
evaluation/mock_interaction/
evaluation/mock_integration/
```

Relatórios curados:

```text
docs/reports/
```

Relatórios brutos gerados por execução são ignorados pelo `.gitignore`.

Verificações relevantes da versão:

```bash
.venv/bin/python -m py_compile agent/*.py evaluation/mock_interaction/*.py evaluation/structural/*.py evaluation/content/*.py
.venv/bin/python evaluation/content/revisa_smoke.py
```

Com LLM real, a suíte principal de revisão é:

```bash
TUTOR_USE_LLM=1 TUTOR_USE_INTENT_LLM=1 LLM_PROVIDER=lmstudio LMSTUDIO_BASE_URL="http://localhost:1234/v1" LMSTUDIO_API_KEY="lm-studio" LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx" .venv/bin/python evaluation/mock_interaction/revisa_flow_suite.py
```

## 14. Limites Atuais

- O corpus mock é pequeno e cobre só os tópicos sintéticos retornados por
  `list_topics`.
- O uso normal espera LLM real via LM Studio ou NVIDIA API.
- Dicas são determinísticas na v1.3 para preservar o contrato pedagógico.
- A interface oficial ainda é CLI.
- Outputs de avaliação são reproduzíveis pelos scripts, mas não ficam
  versionados como JSON/JSONL.
