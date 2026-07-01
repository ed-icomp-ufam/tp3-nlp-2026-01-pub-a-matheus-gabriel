[![Review Assignment Due Date](https://classroom.github.com/assets/deadline-readme-button-22041afd0340ce965d47ae6ef1cefeee28c7c493a6346c4f15d667ab976d596c.svg)](https://classroom.github.com/a/PRMx0ge-)
# TP3 — Trilha A: Agente Tutor Acadêmico (starter)

Starter code do **Agente Tutor Acadêmico** (Trilha A). Agente agnóstico de
domínio: conduz a interação pedagógica e **consome conhecimento exclusivamente
via servidores MCP de conteúdo** (contrato da Seção 3.1). Não traz conhecimento
de disciplina embutido e **não faz coleta externa** (sem web search / fetch).

> ⚠️ Trabalhe **dentro deste repositório gerado** pelo GitHub Classroom. Não crie
> um repositório do zero, não aninhe em subpasta e não renomeie as pastas.

## Estrutura

```
agent/        loop conversacional, cliente MCP e memória do aluno
skills/       tutor-explica, tutor-simulado (obrigatórias) e tutor-revisa (bônus)
evaluation/   resultados das suítes (structural, content, contract, mock_integration, interop)
manifest.json manifesto do componente (Seção 3.1) — preencher
CHECKLIST.md  mapa requisito → onde foi cumprido (guia da correção)
```

## Pré-requisitos: clonar o Kit de Compatibilidade ao lado

O `check_contract`, o `agente_conteudo_mock` e o `tutor_mock` vivem no **Kit de
Compatibilidade**, distribuído como repositório separado. Clone-o **ao lado**
deste:

```bash
# a partir da pasta que contém este repositório:
git clone <URL-do-kit-compatibilidade> ../kit-compatibilidade
```

Layout esperado:

```
trabalhos/
├── <seu-repo-trilha-a>/   ← você está aqui
└── kit-compatibilidade/   ← clonado ao lado
```

## Setup

```bash
python -m venv .venv && source .venv/bin/activate    # Python >= 3.10
pip install -r requirements.txt
```

Defina o acesso ao **modelo base** (open-source 7–8B, local ou API gratuita —
ver Seção 3) por variável de ambiente; documente a escolha no relatório.

## Desenvolvimento na Fase 1 (contra o mock)

Desenvolva o tutor conectado ao **`agente_conteudo_mock`** do kit. Aponte o
cliente MCP do agente para o comando do mock em `agent/mcp_config.example.json`
(copie para `agent/mcp_config.json` e ajuste):

```bash
# subir o mock manualmente (opcional, para inspeção):
( cd ../kit-compatibilidade && python -m agente_conteudo_mock )

# rodar o tutor:
python -m agent
```

O agente deve **descobrir os tópicos** via `list_topics` e se ajustar à
disciplina retornada — sem hard-coding de disciplina ou de servidor.

## Validação da Fase 1

```bash
# 1.4 — conformidade do contrato contra o mock (rode a partir do kit;
#        sem --target, usa o agente_conteudo_mock embutido):
( cd ../kit-compatibilidade && \
  python -m check_contract --json "$OLDPWD/evaluation/contract/report.json" )

# 1.3 — Suíte Estrutural (~10 itens, skill tutor-explica) com o mock como conteúdo:
#   registre os resultados em evaluation/structural/
```

## O que entregar (resumo — ver CHECKLIST.md)

- `agent/` com loop conversacional, cliente MCP e memória do aluno persistente.
- `skills/tutor-explica` e `skills/tutor-simulado` (obrigatórias); `tutor-revisa` é bônus.
- `manifest.json` preenchido e validado por `check_contract`.
- `evaluation/structural/` e `evaluation/contract/` (Fase 1); `evaluation/interop/` (Fase 2).
- `RELATORIO.pdf` na raiz (máx. 8 páginas, formato SBC).

## Reprodutibilidade (Seção 7)

Decodificação determinística (`temperature=0`, *greedy*), seeds fixas, e a
configuração do cliente MCP versionada. Registre o `corpus_hash` do parceiro em
todas as execuções da fase de tutoria.
