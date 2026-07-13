# CHECKLIST de Aderência — Trilha A (Agente Tutor)

Para cada requisito, indique **onde** foi cumprido (arquivo, função ou seção do
relatório). O preenchimento é usado como guia na correção (Seção 6.7).

## Componente e contrato
- [x] `manifest.json` preenchido (tipo `tutor`, modelo base, skills, formato de memória) — _onde: manifest.json_
- [x] `check_contract` executado contra o servidor de conteúdo — _onde: evaluation/contract/check_contract_result.json; resumo em evaluation/contract/check_contract_summary.md_
- [x] Cliente MCP versionado (`agent/mcp_config(.example).json`); sem hard-coding de disciplina/servidor — _onde: agent/mcp_config.example.json versionado; agent/mcp_config.json ignorado no .gitignore_
- [x] Acesso ao conteúdo **exclusivamente** via contrato MCP; sem coleta externa (verificável por logs) — _onde: agent/mcp_client.py limita as tools; evaluation/structural/appendix_a_tool_audit.json_

## Agente (loop, memória, configuração dinâmica)
- [x] Loop conversacional funcional (`agent/`) — _onde: agent/__main__.py chama TutorLoop.run; agent/loop.py::TutorLoop.handle invoca LangGraph em agent/graph.py_
- [x] Memória do aluno persistente (SQLite) que **influencia** respostas futuras — _onde: agent/memory.py persiste SQLite; agent/graph.py::load_memory carrega; agent/prompts.py usa mastery/dúvidas_
- [x] Descoberta de tópicos via `list_topics` e adaptação à disciplina retornada — _onde: agent/graph.py::discover_topics chama ContentMCPClient.list_topics e salva discipline/topics/corpus_hash no TutorState_
- [x] Citação obrigatória das fontes retornadas pelo MCP — _onde: agent/rag.py atribui [S1]/[S2]; agent/graph.py::validate_citations valida; evaluation/structural/appendix_a_citation_audit.json registra 0 citações inválidas_
- [x] Admissão explícita de incerteza quando o corpus não suporta a resposta — _onde: agent/graph.py retorna recusa segura quando selected_evidence está vazio ou insuficiente_

## Skills
- [x] `skills/tutor-explica/SKILL.md` (gatilhos, citação, incerteza, recusa, tools) — _onde: skills/tutor-explica/SKILL.md_
- [x] `skills/tutor-simulado/SKILL.md` (formato ENADE, sem dicas antes) — _onde: skills/tutor-simulado/SKILL.md_
- [x] (bônus) `skills/tutor-revisa/SKILL.md` funcional — _onde: agent/graph.py implementa fluxo tutor-revisa; agent/memory.py atualiza topic_mastery/frequent_doubts; skills/tutor-revisa/SKILL.md documenta a skill_

## Avaliação
- [x] **Fase 1** — Suíte Estrutural (skill `tutor-explica`) contra o mock → `evaluation/structural/` — _onde: evaluation/structural/appendix_a_report.md; evaluation/structural/appendix_a_report.json; evaluation/structural/appendix_a_runs.jsonl; auditorias em appendix_a_citation_audit.json e appendix_a_tool_audit.json; mapa em evaluation/mock_integration/README.md_
- [x] Regressão unitária de roteamento determinístico, sem LLM — _onde: evaluation/fixtures/routing_cases.json; evaluation/structural/test_intent_routing_cases.py_
- [x] **Fase 2** — Suíte de Conteúdo ENADE (skill `tutor-simulado`) com os 2 agentes sorteados — _onde: evaluation/interop/b_p7/content/; evaluation/interop/b_p8/content/; mapa em evaluation/content/README.md_
- [x] **Fase 2** — Suíte Estrutural (skill `tutor-explica`) em cada conexão — _onde: evaluation/interop/b_p7/structural/; evaluation/interop/b_p8/structural/_
- [x] Relatório de interoperabilidade em `evaluation/interop/` (logs, tabelas, análise) — _onde: evaluation/interop/README.md; resumos e planilhas em evaluation/interop/b_p7/ e evaluation/interop/b_p8/; análise comparativa em docs/fase2_compilacao_geral.md_
- [x] Análise de erros (3–5 casos) no relatório — _onde: RELATORIO.pdf, Seção 5; fonte em relatorio/relatorio.tex_

## Reprodutibilidade (Seção 7)
- [x] Decodificação determinística (`temperature=0`, greedy) — _onde: agent/llm.py::build_chat_model usa temperature=0_
- [x] Seeds fixas para operações estocásticas — _onde: agent/rag.py usa ordenação determinística/seed fixa; agent/graph.py evita seleção aleatória sem seed_
- [x] `corpus_hash` do parceiro registrado nas execuções — _onde: agent/graph.py salva no TutorState; evaluation/structural/appendix_a_report.json e appendix_a_runs.jsonl registram o hash por item_

## Entregáveis gerais
- [x] `README.md` com setup, execução e reprodução — _onde: README.md_
- [x] `requirements.txt` com versões fixadas — _onde: requirements.txt; validado com pip install -r requirements.txt e pip check_
- [x] `RELATORIO.pdf` na raiz (máx. 8 páginas, formato SBC, texto selecionável) — _onde: RELATORIO.pdf; fonte e figuras reproduzíveis em relatorio/_

## Bônus técnicos
- [x] Comparação entre dois modelos base — _onde: evaluation/model_comparison/model_comparison_summary.md; resultados por modelo em evaluation/model_comparison/_
- [x] Mais de dois pares de interoperabilidade — _onde: terceira conexão com B-G1 em evaluation/interop/calculo2_b_g1/_

## Bônus de divulgação (Seção 5) — opcional
- [x] **opt-in**: autorizo a inclusão do meu repositório no post coletivo da disciplina no Medium — **(x) sim   ( ) não**
  - [x] Repositório público só após as notas — _onde: README.md, seção "Atribuição, licença e divulgação"_
  - [x] Licença permissiva — _onde: LICENSE (MIT)_
  - [x] Atribuição explícita — _onde: README.md, seção "Atribuição, licença e divulgação"_
  - [x] Sem republicar enunciados completos do ENADE — _onde: README.md declara a restrição; catálogos versionados contêm apenas edição, número, gabarito e links oficiais; estados locais e enunciados são ignorados pelo .gitignore_
