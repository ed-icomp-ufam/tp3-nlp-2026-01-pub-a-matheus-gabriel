# Arquitetura atual do agente

Escopo: auditoria estatica, sem alteracao de codigo.

## Fluxo LangGraph

O grafo e construido em `agent/graph.py` por `build_graph`. A sequencia atual e linear:

1. `init_turn`
2. `discover_topics`
3. `load_memory`
4. `build_session_context`
5. `route_skill`
6. `plan_query`
7. `retrieve_evidence`
8. `rerank_evidence`
9. `build_prompt`
10. `generate_answer`
11. `validate_citations`
12. `update_memory`
13. `write_logs`
14. `END`

Nao ha arestas condicionais no LangGraph; as decisoes de pular RAG, usar resposta direta, usar fallback ou acionar skill ficam dentro dos nos.

## Nos principais

- `init_turn`: fixa `seed` e inicio de latencia.
- `discover_topics`: chama `mcp_client.list_topics`; atualiza `topics`, `discipline`, `corpus_hash`, `active_server`.
- `load_memory`: chama `MemoryStore.get_prompt_context` e marca sinais usados.
- `build_session_context`: compacta mensagens recentes, recupera fontes da ultima resposta e pendencia de revisao.
- `route_skill`: usa `classify_intent` para preencher `skill`, `intent`, `pending_review_action`, `topic_hint` e `normalized_input`.
- `plan_query`: evita RAG para saudacao, escopo, fontes anteriores e cancelamento; resolve topico e monta ate 5 queries.
- `retrieve_evidence`: chama `corpus_query` para cada query com `k=5` e `filters=None`; deduplica chunks.
- `rerank_evidence`: reranqueia, filtra por topico, verifica suficiência e chama `get_chunk`.
- `build_prompt`: atribui IDs `[S1]`, `[S2]`, monta prompt por skill.
- `generate_answer`: responde comandos diretos, recusa sem evidencia, usa LLM quando habilitado ou fallback deterministico.
- `validate_citations`: remove citacoes invalidas, anexa fontes quando necessario ou usa fallback deterministico.
- `update_memory`: salva sessao, mensagens, fontes, estado de revisao e sinais de aprendizagem.
- `write_logs`: grava JSONL via `agent/logging_utils.py`.

## Campos principais do estado

Definidos em `agent/state.py` (`TutorState`): `user_id`, `session_id`, `user_input`, `skill`, `intent`, `intent_source`, `memory`, `session_context`, `topic_context`, `pending_review`, `pending_review_action`, `normalized_input`, `topics`, `discipline`, `active_server`, `queries`, `chunks`, `selected_evidence`, `prompt`, `answer`, `citations`, `corpus_hash`, `errors`, `tool_calls`, `model`, `temperature`, `latency_ms`, `memory_signals_used`, `seed`.

## Chamadas de LLM

- Classificacao de intencao: `agent/intent.py`, `classify_intent`, quando `TUTOR_USE_INTENT_LLM`/`TUTOR_USE_LLM` permite.
- Geracao principal: `agent/graph.py`, `generate_answer`, via `build_chat_model().ainvoke`.
- Configuracao: `agent/llm.py`; provider `lmstudio` ou `nvidia`, temperatura 0.

## Fallback

Fallback entra em tres camadas:

- Classificacao: `deterministic_intent` quando LLM de intencao esta desligada ou falha.
- Geração: `_deterministic_answer` quando LLM esta desligada/falha ou para objetiva de `tutor-simulado`.
- Validação: `_deterministic_fallback` quando resposta do LLM viola formato, cita fontes invalidas ou recusa apesar de haver evidencia.

Risco: fallback deterministico ajuda a estabilidade, mas pode esconder falhas reais da LLM na avaliacao se os logs nao forem analisados.

## MCP

- Cliente: `agent/mcp_client.py`, classe `ContentMCPClient`.
- Allowlist: `ALLOWED_TOOLS = {"list_topics", "corpus_query", "get_chunk"}`.
- Config: `agent/mcp_config.json`, com fallback para `agent/mcp_config.example.json`.
- Chamadas:
  - `discover_topics` -> `list_topics`
  - `retrieve_evidence` -> `corpus_query(query, k=5, filters=None)`
  - `rerank_evidence` -> `get_chunk(chunk_id)`
- Logs de tool calls sao acumulados em `ContentMCPClient.tool_calls`.

## Memoria

- Persistencia SQLite em `data/memory/tutor_memory.sqlite` por padrao.
- Schema em `agent/memory_schema.sql`.
- Leitura:
  - `load_memory` usa `get_prompt_context`.
  - `build_session_context` usa `get_last_answer_sources` e `pending_review`.
- Escrita:
  - `update_memory` salva mensagens, fontes, revisao pendente/concluida/cancelada.
  - `_update_learning_memory` atualiza `topic_mastery` e `frequent_doubts`.

## Fontes

- Atribuicao: `assign_source_ids` em `agent/rag.py`.
- Formatacao: `citation_lines`.
- Validacao sintatica: `validate_citation_ids` e `strip_invalid_citations`.
- Salvamento: `MemoryStore.save_answer_sources`.
- Recuperacao da resposta anterior: `MemoryStore.get_last_answer_sources`, exposta por `_sources_answer`.
- Lacuna: validacao atual confirma IDs disponiveis, mas nao prova semanticamente que a fonte sustenta cada afirmacao.

## Logs

- `agent/logging_utils.py` grava em `evaluation/structural/tutor_runs.jsonl` por padrao, ou `TUTOR_LOG_PATH`.
- `execution_record` inclui input, skill, intent, servidor, disciplina, hash, tool calls, queries, chunks usados, citations, resposta, latencia, modelo, temperatura, erros, sinais de memoria e seed.
- Lacuna: a Suite Estrutural oficial pede decisao passa/falha por item; isso ainda precisa aparecer em artefato consolidado da suite.
