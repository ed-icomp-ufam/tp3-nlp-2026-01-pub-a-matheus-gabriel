# Protocolo ENADE para o parceiro B-G1

O parceiro disponibiliza uma curadoria com 20 referências ENADE, incluindo número, edição, tipo, tópico, gabarito e URL oficial. O arquivo não traz os enunciados completos, em conformidade com a restrição de não republicá-los no repositório.

## Como executar

1. Abra as provas oficiais indicadas em `../tp3-trilha-b-calculo2/evaluation/content/enade_curadoria_calculo2.json`.
2. Use os 20 itens curados em uma sessão local. Não adicione o texto integral das questões ao Git.
3. Para cada item, envie o enunciado ao tutor com a configuração `agent/mcp_config.interop-calculo2.json` e a skill `tutor-simulado`.
4. Registre somente: edição, número da questão, tópico, tipo, gabarito, resposta do tutor, acerto, fontes citadas, hash do corpus e observações.
5. Para as objetivas, reporte acurácia, citações e alucinação; para a discursiva, reporte BERTScore e avaliação nas dimensões de utilidade, coerência, fidelidade ao padrão de resposta e adequação do tom.

## Planilha sugerida

| prova | questão | tópico | tipo | gabarito | resposta do tutor | acerto | fontes válidas | observação |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| ENADE Matemática |  |  |  |  |  |  |  |  |

## Execução realizada

A suíte foi executada em 12 de julho de 2026 com os 20 itens da curadoria original: 19 questões objetivas e a D4 discursiva de 2021. Os enunciados permaneceram em `content/local/question_texts.json`, ignorado pelo Git, e os metadados versionáveis foram registrados em `content/questions.csv`.

```bash
.venv/bin/python -m evaluation.interop.run_content \
  --config agent/mcp_config.interop-calculo2.json \
  --partner-id b_g1 \
  --student-id enade-b-g1 \
  --questions evaluation/interop/calculo2_b_g1/content/questions.csv \
  --question-texts evaluation/interop/calculo2_b_g1/content/local/question_texts.json \
  --output evaluation/interop/calculo2_b_g1/content/results \
  --memory evaluation/interop/calculo2_b_g1/content/results/memory.sqlite \
  --log-path evaluation/interop/calculo2_b_g1/content/results/tutor_runs.jsonl
```

As 20 execuções foram tecnicamente bem-sucedidas. O tutor marcou as 19 objetivas como `indeterminada`, resultando em 0/19 acertos e 0% de acurácia. Na D4, tratou incorretamente a questão como objetiva e não resolveu os itens a/b. O BERTScore foi `P=0,513701`, `R=0,486785` e `F1=0,499881`. Gabriel Rafael e Matheus Henrique avaliaram a resposta independentemente e registraram notas `(1, 2, 1, 1)` e `(1, 1, 1, 1)` para utilidade, coerência, fidelidade e adequação do tom. Houve concordância exata em três das quatro dimensões (75%); a única divergência foi de um ponto em coerência. Consulte `content/results/summary.md`, `discursive_metrics.csv` e `discursive_evaluation.csv`.

## Divergência documental do parceiro

O README e o `manifest.json` do parceiro informam edições 2021 e 2017. Entretanto, a curadoria efetiva referencia seis itens de 2021 e quatorze itens da prova de Matemática Bacharelado de 2014. A avaliação e o relatório usam as edições efetivamente presentes na curadoria: **2021 e 2014**.
