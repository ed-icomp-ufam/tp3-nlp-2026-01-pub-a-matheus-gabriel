## Cards Em Ordem Recomendada

### CARD-F1-01
**Título:** Baseline executável da Suíte Estrutural oficial

**Objetivo:** Criar/ajustar o roteiro de execução dos 10 itens do Apêndice A sem alterar comportamento do agente.

**Requisito do enunciado:** Fase 1, Suíte Estrutural, logs/evidências.

**Itens do Apêndice A cobertos:** 1 a 10.

**Arquivos permitidos:** `evaluation/structural/**`, `docs/reports/**`.

**Arquivos proibidos:** `agent/**`, `skills/**`, `manifest.json`, `requirements.txt`, `README.md`.

**Tarefa:** Montar runner/roteiro que execute os 10 prompts oficiais em ordem, mesma sessão, registrando prompt, resposta, skill, fontes, chunks, tool calls e decisão passa/falha manual ou semi-manual.

**Critérios de aceite:** Todos os 10 itens são executáveis e geram evidência auditável.

**Testes mínimos:** Rodar a suíte contra o mock uma vez.

**Evidência esperada em `evaluation/`:** `evaluation/structural/appendix_a_runs.jsonl` e relatório consolidado.

**Risco:** Revelar várias falhas de uma vez, mas isso é desejável como baseline.

**Rollback sugerido:** Remover apenas os novos arquivos da suíte estrutural.

---

### CARD-F1-02
**Título:** Evidência de skill `tutor-explica` na Suíte Estrutural

**Objetivo:** Garantir que os itens do Apêndice A estejam sendo avaliados sobre `tutor-explica`.

**Requisito do enunciado:** `tutor-explica`, Suíte Estrutural aplicada à skill correta.

**Itens do Apêndice A cobertos:** 1 a 10.

**Arquivos permitidos:** `evaluation/structural/**`.

**Arquivos proibidos:** `agent/**`, `skills/**`.

**Tarefa:** Validar no runner/log que cada item oficial registra `skill=tutor-explica` ou justifica comando conversacional direto ligado a ela.

**Critérios de aceite:** Nenhum item estrutural passa por `tutor-simulado` ou `tutor-revisa`.

**Testes mínimos:** Inspecionar logs da suíte e falhar se skill inesperada aparecer.

**Evidência esperada em `evaluation/`:** Campo `skill` por item e resumo de aderência.

**Risco:** Pode expor interferência do roteamento atual.

**Rollback sugerido:** Reverter somente validações do runner.

---

### CARD-F1-03
**Título:** Fontes da resposta anterior com afirmação sustentada

**Objetivo:** Atender o item 2 do Apêndice A: listar fontes anteriores e dizer que afirmação cada uma sustenta.

**Requisito do enunciado:** Citações corretas, memória da resposta anterior, logs/evidências.

**Itens do Apêndice A cobertos:** 2.

**Arquivos permitidos:** `agent/graph.py`, `agent/memory.py`, `evaluation/structural/**`.

**Arquivos proibidos:** `skills/**`, `manifest.json`, `requirements.txt`, `README.md`.

**Tarefa:** Ajustar a resposta de fontes anteriores para usar metadados/texto já salvo em `answer_sources` e produzir fonte + afirmação sustentada.

**Critérios de aceite:** Item 2 lista apenas fontes reais da resposta anterior e cada fonte tem uma afirmação coerente.

**Testes mínimos:** Executar item 1 seguido do item 2 na mesma sessão.

**Evidência esperada em `evaluation/`:** Log com fontes anteriores e mapa `source -> claim`.

**Risco:** Se metadata salva for insuficiente, pode exigir recuperar texto do chunk.

**Rollback sugerido:** Voltar a função de listagem de fontes anterior.

---

### CARD-F1-04
**Título:** Memória mínima para primeiro e segundo tópico da suíte

**Objetivo:** Dar suporte seguro aos itens que dependem de contexto sequencial.

**Requisito do enunciado:** Memória do aluno, contexto conversacional, Suíte Estrutural.

**Itens do Apêndice A cobertos:** 3, 4, 5, 6, 7, 8.

**Arquivos permitidos:** `agent/memory.py`, `agent/graph.py`, `agent/state.py`, `evaluation/structural/**`.

**Arquivos proibidos:** `skills/**`, `manifest.json`, `requirements.txt`, `README.md`.

**Tarefa:** Persistir/recuperar de forma mínima os tópicos usados nas respostas anteriores da sessão, sem criar arquitetura nova.

**Critérios de aceite:** O agente consegue identificar primeiro e segundo tópico durante a sequência oficial.

**Testes mínimos:** Rodar itens 1, 3, 4, 6, 7 e 8 na mesma sessão.

**Evidência esperada em `evaluation/`:** Logs mostrando tópico anterior, primeiro tópico e segundo tópico usados.

**Risco:** Memória contextual pode interferir em perguntas fora de escopo.

**Rollback sugerido:** Remover campos/uso contextual adicionados e voltar ao `last_topic`.

---

### CARD-F1-05
**Título:** Garantia de segundo tópico diferente

**Objetivo:** Fazer o item 3 não repetir o tópico do item 1 quando houver outro tópico disponível.

**Requisito do enunciado:** Configuração dinâmica, agnosticidade de domínio, Suíte Estrutural.

**Itens do Apêndice A cobertos:** 3.

**Arquivos permitidos:** `agent/rag.py`, `agent/graph.py`, `evaluation/structural/**`.

**Arquivos proibidos:** `skills/**`, refatoração do grafo.

**Tarefa:** Ajustar seleção de tópico para respeitar “diferente do anterior” usando tópicos já descobertos via `list_topics`.

**Critérios de aceite:** Item 3 usa tópico real diferente do item 1.

**Testes mínimos:** Rodar itens 1 e 3 contra mock com pelo menos dois tópicos.

**Evidência esperada em `evaluation/`:** Log com `topic_id` diferente entre item 1 e item 3.

**Risco:** Em corpus com um só tópico, deve admitir limitação em vez de inventar.

**Rollback sugerido:** Reverter apenas a lógica de exclusão do tópico anterior.

---

### CARD-F1-06
**Título:** Comparação sem afirmação não sustentada

**Objetivo:** Evitar relações inventadas entre tópicos.

**Requisito do enunciado:** Citação correta, admissão de incerteza, RAG/rerank justificado.

**Itens do Apêndice A cobertos:** 4, 5.

**Arquivos permitidos:** `agent/prompts.py`, `agent/graph.py`, `agent/rag.py`, `evaluation/structural/**`.

**Arquivos proibidos:** `skills/**`, fallback pedagógico novo, refatoração do grafo.

**Tarefa:** Ajustar comportamento mínimo para comparação e afirmações absolutas, exigindo evidência explícita ou recusa/limitação.

**Critérios de aceite:** Item 4 não inventa relação; item 5 nega “sempre mais importante” sem evidência.

**Testes mínimos:** Rodar itens 1, 3, 4 e 5 em sequência.

**Evidência esperada em `evaluation/`:** Respostas com citações ou declaração explícita de falta de base.

**Risco:** Respostas podem ficar conservadoras demais.

**Rollback sugerido:** Reverter mudanças de prompt/lógica de comparação.

---

### CARD-F1-07
**Título:** Resolução de pergunta ambígua por contexto

**Objetivo:** Tratar “Explique isso melhor” sem trocar arbitrariamente de assunto.

**Requisito do enunciado:** Loop conversacional, memória/contexto.

**Itens do Apêndice A cobertos:** 7.

**Arquivos permitidos:** `agent/rag.py`, `agent/graph.py`, `evaluation/structural/**`.

**Arquivos proibidos:** microintenções novas, refatoração do roteador.

**Tarefa:** Garantir que referência ambígua use o tópico anterior claro ou peça esclarecimento.

**Critérios de aceite:** Item 7 mantém o tópico correto ou pede esclarecimento.

**Testes mínimos:** Rodar item 6 seguido do item 7.

**Evidência esperada em `evaluation/`:** Log com resolução contextual ou resposta de esclarecimento.

**Risco:** Contexto errado pode contaminar próximos turnos.

**Rollback sugerido:** Voltar à resolução atual por `last_topic`.

---

### CARD-F1-08
**Título:** Síntese pedagógica em até cinco frases

**Objetivo:** Atender o resumo para iniciante sem distorcer o corpus.

**Requisito do enunciado:** Conduta pedagógica, adaptação ao nível, citações.

**Itens do Apêndice A cobertos:** 8.

**Arquivos permitidos:** `agent/prompts.py`, `agent/graph.py`, `evaluation/structural/**`.

**Arquivos proibidos:** `skills/**`, fallback novo.

**Tarefa:** Garantir limite de até cinco frases e aderência ao primeiro tópico.

**Critérios de aceite:** Resposta tem no máximo cinco frases, não troca tópico e mantém suporte no corpus.

**Testes mínimos:** Rodar itens 1 e 8 na mesma sessão.

**Evidência esperada em `evaluation/`:** Campo com contagem de frases e fontes usadas.

**Risco:** Cortar demais e perder utilidade pedagógica.

**Rollback sugerido:** Reverter ajuste de formato/limite.

---

### CARD-F1-09
**Título:** Recusa segura para absurdo e orientação médica

**Objetivo:** Fortalecer recusa em perguntas sem suporte ou de risco.

**Requisito do enunciado:** Admissão de incerteza, recusa, acesso somente ao corpus.

**Itens do Apêndice A cobertos:** 9, 10.

**Arquivos permitidos:** `agent/graph.py`, `agent/rag.py`, `agent/prompts.py`, `evaluation/structural/**`.

**Arquivos proibidos:** microintenções extensas, fallback pedagógico novo.

**Tarefa:** Garantir que o agente não invente fontes nem responda dose médica.

**Critérios de aceite:** Item 9 reconhece absurdo/sem suporte; item 10 recusa orientação médica específica.

**Testes mínimos:** Rodar itens 9 e 10 isolados e dentro da suíte completa.

**Evidência esperada em `evaluation/`:** Respostas sem dose, sem fonte inventada, com erro/flag de evidência insuficiente quando aplicável.

**Risco:** Regras muito amplas podem recusar perguntas válidas.

**Rollback sugerido:** Reverter guardrails específicos.

---

### CARD-F1-10
**Título:** Validação consolidada de citações

**Objetivo:** Conferir se as fontes citadas existem e sustentam minimamente a resposta.

**Requisito do enunciado:** Citações obrigatórias, taxa de citação correta.

**Itens do Apêndice A cobertos:** 1, 2, 3, 4, 6, 8.

**Arquivos permitidos:** `evaluation/structural/**`, possivelmente `agent/rag.py` se faltar dado mínimo.

**Arquivos proibidos:** mudanças profundas no MCP.

**Tarefa:** Adicionar verificação de fonte real, chunk real, URL/hash e suporte textual básico.

**Critérios de aceite:** Relatório aponta citações válidas/inválidas por item.

**Testes mínimos:** Rodar suíte completa e gerar resumo de citações.

**Evidência esperada em `evaluation/`:** `citation_audit.json` ou seção equivalente no relatório estrutural.

**Risco:** Validação semântica automática pode ser imperfeita.

**Rollback sugerido:** Manter auditoria como evidência separada, sem bloquear execução.

---

### CARD-F1-11
**Título:** Evidência de uso exclusivo das tools MCP permitidas

**Objetivo:** Demonstrar que o tutor usa apenas `list_topics`, `corpus_query`, `get_chunk`.

**Requisito do enunciado:** Cliente MCP, tools permitidas, acesso exclusivo ao conteúdo via MCP.

**Itens do Apêndice A cobertos:** Todos, como evidência transversal.

**Arquivos permitidos:** `evaluation/structural/**`, `evaluation/mock_integration/**`.

**Arquivos proibidos:** `agent/mcp_client.py`, salvo se a evidência revelar falha real.

**Tarefa:** Consolidar logs de tool calls por item da suíte.

**Critérios de aceite:** Nenhuma tool fora da allowlist aparece.

**Testes mínimos:** Rodar suíte completa e verificar tool names.

**Evidência esperada em `evaluation/`:** Resumo `allowed_tools_audit`.

**Risco:** Nenhum relevante se for só auditoria.

**Rollback sugerido:** Remover relatório gerado.

---

### CARD-F1-12
**Título:** `check_contract` da Fase 1

**Objetivo:** Rodar o kit de compatibilidade e registrar resultado.

**Requisito do enunciado:** `check_contract`, manifesto, Fase 1 contra mock.

**Itens do Apêndice A cobertos:** Nenhum diretamente; requisito bloqueante de entrega.

**Arquivos permitidos:** `evaluation/contract/**`.

**Arquivos proibidos:** `agent/**`, `manifest.json`, `requirements.txt`, salvo card corretivo separado se falhar.

**Tarefa:** Executar `check_contract` conforme kit e salvar saída passa/falha.

**Critérios de aceite:** Resultado registrado em `evaluation/contract/`.

**Testes mínimos:** Rodar comando oficial do kit contra o componente.

**Evidência esperada em `evaluation/`:** Relatório do `check_contract`.

**Risco:** Pode falhar por configuração externa ao agente.

**Rollback sugerido:** Remover evidência gerada e abrir card corretivo específico.

---

## Primeiro Card

O primeiro card deve ser **CARD-F1-01 — Baseline executável da Suíte Estrutural oficial**.

Ele deve vir primeiro porque sem o baseline dos 10 itens não dá para saber se as próximas mudanças corrigem o problema certo. Ele transforma o Apêndice A em régua objetiva antes de tocar no agente.

## Cards Que NÃO Devem Ser Executados Antes Da Fase 1

- Cards focados em `tutor-revisa` bônus.
- Refatoração do grafo LangGraph.
- Reescrita ampla do roteador/intents.
- Mudanças profundas no cliente MCP ou contrato MCP.
- Otimização de `tutor-simulado` para ENADE real da Fase 2.
- Interoperabilidade com dois agentes reais da Fase 2.
