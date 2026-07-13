# Suíte de Conteúdo

Na Trilha A, a Suíte de Conteúdo é aplicada na Fase 2 a cada servidor MCP de
conteúdo. Para evitar duplicação, os catálogos e resultados estão organizados
por parceiro:

- `evaluation/interop/b_p7/content/`: Contabilidade I, B-P7;
- `evaluation/interop/b_p8/content/`: Cálculo I, B-P8;
- `evaluation/interop/calculo2_b_g1/content/`: Cálculo II, B-G1, conexão
  adicional.

Os arquivos `questions.csv` registram somente edição, número da questão,
gabarito, tópico e links oficiais. Enunciados completos e estados locais de
execução permanecem fora do Git. Para B-P7 e B-P8, os arquivos `run.json`,
`responses.jsonl` e `mcp_calls.jsonl` preservam os registros originais com
sanitização apenas dos enunciados ENADE, das queries derivadas e do texto
integral dos chunks.
