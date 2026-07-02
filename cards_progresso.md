# Progresso dos Cards — Trilha A

Plano base: `../Trilha A com LangGraph, MCP Adapter, LM Studio e SQLite.md`
Marco geral: `../PRD simples para desenvolvimento do trabalho.md`
Cards: `../Cards de Desenvolvimento — Trilha A.md`

## Cards relevantes até a Milestone 9

- CARD-000: protocolo aplicado.
- CARD-001 a CARD-025: relevantes para Milestones 0 a 7.
- CARD-027: relevante para Milestone 8.
- CARD-024: relevante para Milestone 9.
- CARD-028 e CARD-029: relevantes para Milestone 6.
- CARD-026 e CARD-030 em diante: fora do corte atual.

## Concluídos

- CARD-001 — Estrutura base validada.
- CARD-002 — Manifesto inicial preenchido.
- CARD-003 — Dependências fixadas em `requirements.txt`.
- CARD-004 — Cliente LM Studio configurado em `agent/llm.py`.
- CARD-005 — Entrada oficial e loop mínimo preservados.
- CARD-006 — Schema SQLite versionado.
- CARD-007 — `MemoryStore` SQLite com smoke test.
- CARD-008 — Config MCP versionada e config local ignorada.
- CARD-009 — `check_contract` salvo em `evaluation/contract/`.
- CARD-010 — `ContentMCPClient` com allowlist.
- CARD-011 — Envelopes MCP normalizados e erro tratado.
- CARD-012 — `TutorState` e esqueleto LangGraph.
- CARD-013 — `TutorLoop.handle` conectado ao LangGraph.
- CARD-014 — Descoberta de tópicos via `list_topics`.
- CARD-015 — Planejamento determinístico de queries.
- CARD-016 — Recuperação de evidências via `corpus_query`.
- CARD-017 — Reranking local simples.
- CARD-018 — Prompts versionados.
- CARD-019 — Citações `[S1]` e persistência de fontes.
- CARD-020 — Recusa segura sem evidência.
- CARD-021 — `tutor-explica` vertical.
- CARD-022 — Logs JSONL.
- CARD-023 — Suíte estrutural Fase 1.
- CARD-024 — Memória influencia respostas.
- CARD-025 — `tutor-simulado`.
- CARD-027 — `tutor-revisa`.
- CARD-028 — Reprodutibilidade determinística.
- CARD-029 — Persistência/auditoria de `corpus_hash`.

## Evidências

- `python -m json.tool manifest.json`
- `python -m json.tool agent/mcp_config.example.json`
- `python -m json.tool evaluation/contract/report.json`
- `sqlite3 :memory: < agent/memory_schema.sql`
- `python -m pip install -r requirements.txt`
- `python -m pip check`
- `python -m compileall agent evaluation`
- `python evaluation/structural/memory_smoke.py`
- `python evaluation/mock_integration/mcp_client_smoke.py`
- `python evaluation/structural/run_structural_eval.py`
- `python evaluation/structural/reproducibility_smoke.py`
- `python evaluation/structural/corpus_hash_smoke.py`
- `python evaluation/structural/memory_influence_smoke.py`
- `python evaluation/content/simulado_smoke.py`
- `python evaluation/content/revisa_smoke.py`
- `TUTOR_USE_LMSTUDIO=1 LMSTUDIO_MODEL=qwen2.5-7b-instruct-mlx python -m agent`
- validação de `evaluation/structural/structural_eval.jsonl` com `seed = 202601`

## Pendências fora do corte

- CARD-026: documentar `tutor-explica` e `tutor-simulado` em `SKILL.md`.
- Milestones 10 e 11: avaliações com parceiros, interoperabilidade, README final, manifesto final e relatório.
