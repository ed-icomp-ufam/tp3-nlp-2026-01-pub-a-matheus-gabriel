# CHECKLIST de Aderência — Trilha A (Agente Tutor)

Para cada requisito, indique **onde** foi cumprido (arquivo, função ou seção do
relatório). O preenchimento é usado como guia na correção (Seção 6.7).

## Componente e contrato
- [x] `manifest.json` preenchido (tipo `tutor`, modelo base, skills, formato de memória) — _onde: manifest.json_
- [x] `check_contract` executado contra o servidor de conteúdo e salvo em `evaluation/contract/` — _onde: evaluation/contract/report.json; comando documentado em evaluation/contract/README.md_
- [x] Cliente MCP versionado (`agent/mcp_config(.example).json`); sem hard-coding de disciplina/servidor — _onde: agent/mcp_config.example.json versionado; agent/mcp_config.json ignorado no .gitignore_
- [x] Acesso ao conteúdo **exclusivamente** via contrato MCP; sem coleta externa (verificável por logs) — _onde: evaluation/structural/structural_eval.jsonl registra apenas list_topics/corpus_query; avaliação em evaluation/structural/run_structural_eval.py_

## Agente (loop, memória, configuração dinâmica)
- [x] Loop conversacional funcional (`agent/`) — _onde: agent/__main__.py chama TutorLoop.run; agent/loop.py::TutorLoop.handle invoca LangGraph em agent/graph.py_
- [x] Memória do aluno persistente (JSON/SQLite) que **influencia** respostas futuras — _onde: agent/memory.py persiste SQLite; agent/graph.py::load_memory carrega; agent/prompts.py usa mastery/dúvidas; evidência em evaluation/structural/memory_influence_smoke.py_
- [x] Descoberta de tópicos via `list_topics` e adaptação à disciplina retornada — _onde: agent/graph.py::discover_topics chama ContentMCPClient.list_topics e salva discipline/topics/corpus_hash no TutorState_
- [x] Citação obrigatória das fontes retornadas pelo MCP — _onde: agent/rag.py atribui [S1]/[S2]; agent/graph.py::validate_citations valida; agent/memory.py salva answer_sources_
- [x] Admissão explícita de incerteza quando o corpus não suporta a resposta — _onde: agent/graph.py retorna recusa segura quando selected_evidence está vazio ou insuficiente_

## Skills
- [x] `skills/tutor-explica/SKILL.md` (gatilhos, citação, incerteza, recusa, tools) — _onde: skills/tutor-explica/SKILL.md_
- [x] `skills/tutor-simulado/SKILL.md` (formato ENADE, sem dicas antes) — _onde: skills/tutor-simulado/SKILL.md_
- [x] (bônus) `skills/tutor-revisa/SKILL.md` plenamente funcional — _onde: agent/graph.py implementa fluxo tutor-revisa; agent/memory.py atualiza topic_mastery/frequent_doubts; skills/tutor-revisa/SKILL.md documenta a skill; evidência em evaluation/content/revisa_smoke.py_

## Avaliação
- [x] **Fase 1** — Suíte Estrutural (skill `tutor-explica`) contra o mock → `evaluation/structural/` — _onde: evaluation/structural/run_structural_eval.py, structural_eval.jsonl, report.json e mcp_config_used.json_
- [ ] **Fase 2** — Suíte de Conteúdo ENADE (skill `tutor-simulado`) com os 2 agentes sorteados — _onde:_
- [ ] **Fase 2** — Suíte Estrutural (skill `tutor-explica`) em cada conexão — _onde:_
- [ ] Relatório de interoperabilidade em `evaluation/interop/` (logs, tabelas, análise) — _onde:_
- [ ] Análise de erros (3–5 casos) no relatório — _onde:_

## Reprodutibilidade (Seção 7)
- [x] Decodificação determinística (`temperature=0`, greedy) — _onde: agent/llm.py::build_chat_model usa temperature=0_
- [x] Seeds fixas para operações estocásticas — _onde: agent/rag.py usa ordenação determinística/seed fixa; agent/graph.py evita seleção aleatória sem seed; evidência em evaluation/structural/reproducibility_smoke.py_
- [x] `corpus_hash` do parceiro registrado nas execuções — _onde: agent/graph.py salva no TutorState; agent/memory.py salva em sessions/answer_sources; agent/logging_utils.py registra em JSONL_

## Entregáveis gerais
- [x] `README.md` com setup, execução e reprodução — _onde: README.md; baseline detalhado em BASELINE_TRILHA_A.md_
- [x] `requirements.txt` com versões fixadas — _onde: requirements.txt; validado com pip install -r requirements.txt e pip check_
- [ ] `RELATORIO.pdf` na raiz (máx. 8 páginas, formato SBC, texto selecionável) — _onde:_

## Bônus de divulgação (Seção 5) — opcional
- [ ] **opt-in**: autorizo a inclusão do meu repositório no post coletivo da disciplina no Medium — **( ) sim   ( ) não**
  - Requisitos se "sim": repositório público só após as notas; licença permissiva (MIT/Apache-2.0); atribuição explícita; sem republicar enunciados completos do ENADE.
