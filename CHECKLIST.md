# CHECKLIST de Aderência — Trilha A (Agente Tutor)

Para cada requisito, indique **onde** foi cumprido (arquivo, função ou seção do
relatório). O preenchimento é usado como guia na correção (Seção 6.7).

## Componente e contrato
- [ ] `manifest.json` preenchido (tipo `tutor`, modelo base, skills, formato de memória) — _onde:_
- [ ] `check_contract` executado contra o servidor de conteúdo e salvo em `evaluation/contract/` — _onde:_
- [ ] Cliente MCP versionado (`agent/mcp_config(.example).json`); sem hard-coding de disciplina/servidor — _onde:_
- [ ] Acesso ao conteúdo **exclusivamente** via contrato MCP; sem coleta externa (verificável por logs) — _onde:_

## Agente (loop, memória, configuração dinâmica)
- [ ] Loop conversacional funcional (`agent/`) — _onde:_
- [ ] Memória do aluno persistente (JSON/SQLite) que **influencia** respostas futuras — _onde:_
- [ ] Descoberta de tópicos via `list_topics` e adaptação à disciplina retornada — _onde:_
- [ ] Citação obrigatória das fontes retornadas pelo MCP — _onde:_
- [ ] Admissão explícita de incerteza quando o corpus não suporta a resposta — _onde:_

## Skills
- [ ] `skills/tutor-explica/SKILL.md` (gatilhos, citação, incerteza, recusa, tools) — _onde:_
- [ ] `skills/tutor-simulado/SKILL.md` (formato ENADE, sem dicas antes) — _onde:_
- [ ] (bônus) `skills/tutor-revisa/SKILL.md` plenamente funcional — _onde:_

## Avaliação
- [ ] **Fase 1** — Suíte Estrutural (skill `tutor-explica`) contra o mock → `evaluation/structural/` — _onde:_
- [ ] **Fase 2** — Suíte de Conteúdo ENADE (skill `tutor-simulado`) com os 2 agentes sorteados — _onde:_
- [ ] **Fase 2** — Suíte Estrutural (skill `tutor-explica`) em cada conexão — _onde:_
- [ ] Relatório de interoperabilidade em `evaluation/interop/` (logs, tabelas, análise) — _onde:_
- [ ] Análise de erros (3–5 casos) no relatório — _onde:_

## Reprodutibilidade (Seção 7)
- [ ] Decodificação determinística (`temperature=0`, greedy) — _onde:_
- [ ] Seeds fixas para operações estocásticas — _onde:_
- [ ] `corpus_hash` do parceiro registrado nas execuções — _onde:_

## Entregáveis gerais
- [ ] `README.md` com setup, execução e reprodução — _onde:_
- [ ] `requirements.txt` com versões fixadas — _onde:_
- [ ] `RELATORIO.pdf` na raiz (máx. 8 páginas, formato SBC, texto selecionável) — _onde:_

## Bônus de divulgação (Seção 5) — opcional
- [ ] **opt-in**: autorizo a inclusão do meu repositório no post coletivo da disciplina no Medium — **( ) sim   ( ) não**
  - Requisitos se "sim": repositório público só após as notas; licença permissiva (MIT/Apache-2.0); atribuição explícita; sem republicar enunciados completos do ENADE.
