# Comparação Entre Modelos Base

Este diretório prepara o bônus técnico de comparação entre dois modelos base da
Trilha A sem sobrescrever as evidências finais da Fase 1 em
`evaluation/structural/`.

## Rodar a comparação

Com LM Studio ativo e os modelos disponíveis:

```bash
.venv/bin/python evaluation/model_comparison/run_model_comparison.py \
  --models qwen2.5-7b-instruct-mlx google/gemma-4-e4b
```

O runner executa a mesma Suíte Estrutural do Apêndice A para cada modelo e grava
em subpastas separadas:

```text
evaluation/model_comparison/
├── qwen2.5-7b-instruct-mlx/
│   ├── appendix_a_report.md
│   ├── appendix_a_report.json
│   ├── appendix_a_runs.jsonl
│   ├── appendix_a_citation_audit.json
│   └── appendix_a_tool_audit.json
└── google-gemma-4-e4b/
    └── ...
```

Logs brutos duplicados, como `appendix_a_tutor_runs.jsonl`, continuam ignorados.

## Gerar resumo comparativo

Depois das execuções:

```bash
.venv/bin/python evaluation/model_comparison/summarize_model_comparison.py
```

Saídas esperadas:

- `evaluation/model_comparison/model_comparison_summary.md`
- `evaluation/model_comparison/model_comparison_summary.json`

O resumo compara itens executados, passes/falhas, citações inválidas, tools fora
da allowlist, modelo registrado em `llm_config` e pontos que exigem revisão
manual, especialmente os itens 5, 9 e 10.
