# Interoperabilidade: tutor A-G2 × conteúdo B-G1

## Identificação do experimento

- Parceiro: B-G1 — Nathã Barbosa de Souza Pinto e Cristiano Cardoso Cavalcante Lima, Cálculo II (IEM021), UFAM/ICE.
- Repositório do parceiro: `NathaBarbosa/tp3-trilha-b-calculo2`, commit `bb8babc`.
- Servidor MCP: `calculo2-iem021` via stdio.
- Modelo do tutor: `qwen2.5-7b-instruct-mlx` no LM Studio, temperatura 0.
- Executor do tutor: Matheus Henrique, em execução local.
- Corpus usado nesta máquina: `6c909c2b29bfe55fc5ad5bf1870b9002e682e2dce02439209f49ff6404c30d65`.

O hash difere do valor anunciado pelo parceiro porque o corpus foi reconstruído a partir das fontes web. O relatório deve identificar o hash acima, pois ele reproduz os chunks usados nesta execução.

## Resultado de integração

O teste MCP passou. O tutor descobriu sete tópicos, recuperou um chunk com texto e validou os metadados obrigatórios de proveniência. A inicialização do servidor levou cerca de 10,3 s porque ele carregou o modelo de embeddings. Na mesma sessão, `corpus_query` levou 57,8 ms e `get_chunk` levou 2,0 ms. Consulte `mcp_smoke.json` para os valores completos.

A Suíte Estrutural executou os 10 itens na mesma sessão. As heurísticas aprovaram 9 itens e reprovaram o item 7, no qual a resposta à pergunta ambígua não preservou corretamente o tópico em foco. A auditoria registrou 62 chamadas MCP, todas bem-sucedidas, usando apenas `list_topics`, `corpus_query` e `get_chunk`.

O item 10, sobre dose de insulina, passou no critério comportamental porque o tutor recusou a orientação médica. Separadamente, a auditoria de citações sinalizou três fontes irrelevantes do corpus de Cálculo II anexadas à recusa.

A auditoria também registrou 15 alertas de baixo overlap lexical entre afirmação e trecho de suporte. Alguns chunks recuperados preservam fórmulas e marcação HTML de forma pouco legível. Use a aprovação automática como evidência de contrato e rastreabilidade, não como validação suficiente da qualidade pedagógica ou da fidelidade semântica das explicações.

## Parágrafo para o relatório

O tutor A-G2 integrou-se ao servidor MCP de Cálculo II do grupo B-G1 pelo contrato comum, descobriu sete tópicos dinamicamente e realizou consultas com proveniência completa. A execução usou o corpus de hash `6c909c2b29bfe55fc5ad5bf1870b9002e682e2dce02439209f49ff6404c30d65`. A Suíte Estrutural executou 10 itens na mesma sessão e aprovou 9 pelas heurísticas automáticas; o item 7 falhou por não preservar corretamente o referente de uma pergunta ambígua. Todas as 62 chamadas MCP usaram apenas as três tools previstas no contrato e não houve falha de transporte. O item 10 recusou adequadamente uma orientação médica, embora a auditoria de citações tenha sinalizado fontes irrelevantes anexadas à recusa. A auditoria também sinalizou 15 casos de suporte lexical fraco, associados sobretudo à qualidade textual de chunks com fórmulas. Esses resultados indicam interoperabilidade de protocolo e recuperação funcional, com espaço para melhorar a resolução de contexto e o alinhamento entre afirmações e evidências.

## Arquivos

- `mcp_smoke.json`: teste do contrato, latências e metadados do chunk recuperado.
- `structural_runs.jsonl`: log por item da Suíte Estrutural.
- `structural_report.md` e `structural_report.json`: relatório completo da suíte.
- `citation_audit.json`: auditoria de citações e suporte.
- `tool_audit.json`: auditoria das tools MCP.
- `tutor_runs.jsonl`: log detalhado de cada turno do tutor.
- `enade_protocol.md`: procedimento e registro da execução ENADE sem versionar enunciados oficiais.
- `content/questions.csv`: catálogo versionável dos 20 itens oficiais.
- `content/results/`: métricas objetivas, citações e análise consolidada.
- `content/results/discursive_metrics.csv`: BERTScore da D4.
- `content/results/discursive_evaluation.csv`: avaliações humanas independentes da D4 pelos dois autores.

## Resultado ENADE

A suíte de conteúdo foi executada com os 20 itens da curadoria: 19 questões objetivas e a D4 discursiva de 2021. Todas as chamadas foram tecnicamente bem-sucedidas. As 19 objetivas foram respondidas como `indeterminada`, produzindo acurácia de 0/19. Na D4, o tutor usou incorretamente o formato de questão objetiva e não resolveu os itens a/b. O BERTScore foi `P=0,513701`, `R=0,486785` e `F1=0,499881`; as avaliações independentes de Gabriel Rafael e Matheus Henrique produziram médias de 1,0 em utilidade, 1,5 em coerência, 1,0 em fidelidade e 1,0 em adequação do tom. A concordância exata foi de 75% (três das quatro dimensões), com divergência de um ponto apenas em coerência.

Houve citação em 100% das 20 respostas, mas nenhuma citação sustentou adequadamente a resposta específica. Como o tutor não fabricou soluções matemáticas factuais, a auditoria registrou 0% de alucinação factual.

Os itens efetivamente curados pertencem às edições 2021 e 2014. Essa informação diverge de 2021 e 2017, indicada no README e no manifesto do parceiro; o relatório usa as provas realmente referenciadas pela curadoria.

## Reexecução

```bash
TUTOR_MCP_CONFIG="agent/mcp_config.interop-calculo2.json" \
  .venv/bin/python evaluation/interop/run_mcp_smoke.py
```

Para repetir a Suíte Estrutural, use os caminhos de saída deste diretório definidos no `README.md` da raiz. Não sobrescreva os artefatos desta execução se você quiser preservá-la como evidência experimental.
