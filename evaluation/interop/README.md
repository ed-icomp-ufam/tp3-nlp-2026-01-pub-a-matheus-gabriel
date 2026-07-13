# Relatório consolidado de interoperabilidade

Este diretório reúne as evidências da Fase 2 do tutor acadêmico da Trilha A,
desenvolvido por **Gabriel Rafael e Matheus Henrique** (A-G2). O cliente do
tutor permaneceu genérico e acessou os três servidores por `stdio`, usando
somente as tools obrigatórias do contrato MCP: `list_topics`, `corpus_query` e
`get_chunk`.

## Parceiros avaliados

| Grupo | Integrantes | Disciplina | Execução do tutor | Corpus hash da execução |
| --- | --- | --- | --- | --- |
| B-P7 | Gladson Souza de Araújo | Contabilidade I | Gabriel Rafael; NVIDIA API; `meta/llama-3.1-8b-instruct` | `3fb5657c4ed1f57036224553f6dea0770f6fddaf28d5bcb41b888e0802172ff6` |
| B-P8 | Jacó Miranda dos Santos | Cálculo I | Gabriel Rafael; NVIDIA API; `meta/llama-3.1-8b-instruct` | `c8b7a2d7ab81e70f36575a1977f2a9ac935be4335ea7dfe05488c927c88fe165` |
| B-G1 (bônus) | Nathã Barbosa de Souza Pinto e Cristiano Cardoso Cavalcante Lima | Cálculo II | Matheus Henrique; LM Studio local; `qwen2.5-7b-instruct-mlx` | `6c909c2b29bfe55fc5ad5bf1870b9002e682e2dce02439209f49ff6404c30d65` |

## Contrato e conexão

O contrato de referência foi validado na Fase 1 com **12/12 requisitos
aprovados**, incluindo descoberta das três tools, metadados, consistência do
`corpus_hash`, round-trip de chunk e erros estruturados. Nos três servidores
reais, o smoke test confirmou descoberta de tópicos, consulta ao corpus,
recuperação por `chunk_id` e metadados completos, sem falha de transporte.

Evidências: [contrato de referência](../contract/check_contract_summary.md),
[smoke B-P7](b_p7/smoke_test/summary.md),
[smoke B-P8](b_p8/smoke_test/summary.md) e
[smoke B-G1](calculo2_b_g1/mcp_smoke.json).

## Resultados

| Grupo | Suíte Estrutural | Suíte ENADE | Citações na suíte ENADE |
| --- | ---: | ---: | --- |
| B-P7 | 7/10, avaliação manual | 8/20 corretas (40%); 1 indeterminada | 20/20 presentes; 0/20 corretas segundo a auditoria estrita |
| B-P8 | 8/10, avaliação manual | 9/20 corretas (45%) | 20/20 presentes; 0/20 corretas na avaliação detalhada |
| B-G1 (bônus) | 9/10, heurística automática | objetivas: 0/19, com 19 indeterminadas; D4: BERTScore F1 0,499881 | 20/20 presentes; 0/20 corretas e nenhuma solução matemática factual inventada |

Todas as 20 questões de cada integração foram executadas tecnicamente. Os
resultados mostram que o transporte e o contrato permaneceram estáveis, enquanto
o desempenho de conteúdo dependeu do alinhamento entre a questão, a cobertura do
corpus e os trechos recuperados. Em especial, as provas das áreas avaliadas
incluem temas mais amplos que as disciplinas específicas dos parceiros.

No B-G1, a reprovação que determinou o resultado estrutural **9/10** ocorreu no
**item 7**, porque a referência ambígua não manteve o tópico em foco. O **item
10** recusou corretamente uma orientação médica e passou na heurística
estrutural principal; separadamente, a auditoria de citações marcou falha porque
a recusa ainda anexou fontes de Cálculo II que não sustentavam informação
médica. Assim, os dois registros medem critérios distintos.

## Ponte para os artefatos

### B-P7 — Contabilidade I

- [avaliação estrutural manual](b_p7/structural/evaluation.csv)
- [respostas estruturais sanitizadas recuperadas](b_p7/structural/responses_sanitized.jsonl)
- [resumo ENADE](b_p7/content/results/summary.md)
- [metadados originais da execução](b_p7/content/results/run.json)
- [respostas ENADE originais sanitizadas](b_p7/content/results/responses.jsonl)
- [chamadas MCP originais sanitizadas](b_p7/content/results/mcp_calls.jsonl)
- [resultados objetivos](b_p7/content/results/objective_scores.csv)
- [auditoria de citações](b_p7/content/results/citation_evaluation.csv)

### B-P8 — Cálculo I

- [avaliação estrutural manual](b_p8/structural/evaluation.csv)
- [respostas estruturais sanitizadas recuperadas](b_p8/structural/responses_sanitized.jsonl)
- [resumo ENADE](b_p8/content/results/summary.md)
- [metadados originais da execução](b_p8/content/results/run.json)
- [respostas ENADE originais sanitizadas](b_p8/content/results/responses.jsonl)
- [chamadas MCP originais sanitizadas](b_p8/content/results/mcp_calls.jsonl)
- [resultados objetivos](b_p8/content/results/objective_scores.csv)
- [auditoria de citações](b_p8/content/results/citation_evaluation.csv)

### B-G1 — Cálculo II (bônus)

- [documentação da integração](calculo2_b_g1/README.md)
- [relatório estrutural](calculo2_b_g1/structural_report.json)
- [auditoria de tools](calculo2_b_g1/tool_audit.json)
- [auditoria de citações estrutural](calculo2_b_g1/citation_audit.json)
- [resumo ENADE](calculo2_b_g1/content/results/summary.md)
- [resultados objetivos](calculo2_b_g1/content/results/objective_scores.csv)
- [métricas da discursiva](calculo2_b_g1/content/results/discursive_metrics.csv)
- [avaliação humana da discursiva](calculo2_b_g1/content/results/discursive_evaluation.csv)

A análise comparativa e os casos representativos de erro estão consolidados no
`RELATORIO.pdf` da raiz.

Os logs originais de B-P7 e B-P8 foram recuperados após a limpeza inicial do
histórico. `run.json` preserva configuração e proveniência; `responses.jsonl`
preserva respostas, latências, identificadores e fontes; `mcp_calls.jsonl`
preserva tools, ordem, latências e chunks retornados. Para cumprir a restrição de
não republicar provas, foram removidos somente os prompts completos e o texto
integral dos chunks, e as queries foram substituídas por hash e comprimento.
