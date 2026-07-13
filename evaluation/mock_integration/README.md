# Integração com o mock

A validação da Fase 1 foi executada com o agente de conteúdo do Kit de
Compatibilidade, configurado por `agent/mcp_config.example.json`.

As evidências estão nos seguintes locais:

- `evaluation/contract/check_contract_result.json`: verificação do contrato,
  com 12 requisitos aprovados;
- `evaluation/contract/check_contract_summary.md`: resumo da validação;
- `evaluation/structural/appendix_a_report.md`: aplicação dos 10 itens da
  Suíte Estrutural contra o mock;
- `evaluation/structural/appendix_a_tool_audit.json`: comprovação de uso
  exclusivo das tools MCP permitidas;
- `evaluation/structural/appendix_a_citation_audit.json`: auditoria de
  citações.

Este diretório funciona como índice da sessão de integração, sem duplicar os
artefatos versionados nas pastas de contrato e avaliação estrutural.
