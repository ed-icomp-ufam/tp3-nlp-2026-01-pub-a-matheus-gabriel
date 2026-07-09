# check_contract - Fase 1

Executado em: `2026-07-08T22:18:09-04:00`

Diretorio de execucao: `../kit-compatibilidade-tp3`

Comando:

```bash
../trabalho-pr-tico-3-nlp-2026-01-trilha-a-matheus-henrique-e-gabriel-rafael/.venv/bin/python -m check_contract --json ../trabalho-pr-tico-3-nlp-2026-01-trilha-a-matheus-henrique-e-gabriel-rafael/evaluation/contract/check_contract_result.json
```

Alvo validado:

```text
/Users/matheus/Documents/trabalho_nlp_3/trabalho-pr-tico-3-nlp-2026-01-trilha-a-matheus-henrique-e-gabriel-rafael/.venv/bin/python -m agente_conteudo_mock
```

Resultado:

- Codigo de saida: `0`
- Contrato MCP: `1.0`
- Requisitos avaliados: `12`
- Passaram: `12`
- Falharam: `0`
- Pulados: `0`

Artefatos:

- `evaluation/contract/check_contract_result.json`: resultado estruturado emitido pelo kit.
- `evaluation/contract/check_contract_stdout.txt`: saida completa do comando.
- `evaluation/contract/check_contract_exit_code.txt`: codigo de saida capturado.

Conclusao: o `check_contract` oficial passou contra o `agente_conteudo_mock` do kit de compatibilidade.
