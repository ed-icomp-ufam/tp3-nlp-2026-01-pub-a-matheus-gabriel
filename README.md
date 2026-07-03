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

## Escopo congelado

A entrada oficial do tutor é `python -m agent`. O agente deve permanecer
agnóstico de domínio: não há disciplina, tópico ou servidor fixo no código. O
conteúdo acadêmico vem exclusivamente das tools MCP `list_topics`,
`corpus_query` e `get_chunk`; não há web search, scraping, fetch externo ou
indexação própria do corpus.

## Pré-requisitos: clonar o Kit de Compatibilidade ao lado

O `check_contract`, o `agente_conteudo_mock` e o `tutor_mock` vivem no **Kit de
Compatibilidade**, distribuído como repositório separado. Clone-o **ao lado**
deste:

```bash
# a partir da pasta que contém este repositório:
git clone https://github.com/ed-icomp-ufam/kit-compatibilidade-tp3.git ../kit-compatibilidade-tp3
```

Layout esperado:

```
trabalhos/
├── <seu-repo-trilha-a>/   ← você está aqui
└── kit-compatibilidade-tp3/   ← clonado ao lado
```

## Setup

```bash
python3 -m venv .venv                                # Python >= 3.10
source .venv/bin/activate
pip install -r requirements.txt
pip check
```

Copie a configuração local do MCP e ajuste apenas se o kit tiver outro caminho:

```bash
cp agent/mcp_config.example.json agent/mcp_config.json
```

Defina o acesso ao **modelo base** por variável de ambiente. Para LM Studio
local, copie `.env.example` para `.env` ou exporte:

```bash
export LLM_PROVIDER="lmstudio"
export LMSTUDIO_BASE_URL="http://localhost:1234/v1"
export LMSTUDIO_API_KEY="lm-studio"
export LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx"
```

Por padrão, o agente usa LLM real. Para rodar uma suíte determinística sem LLM,
desabilite explicitamente:

```bash
export TUTOR_USE_LLM="0"
```

O classificador de intenção usa o mesmo endpoint OpenAI-compatible quando
disponível. Por padrão ele segue `TUTOR_USE_LLM`; para desligar apenas essa
chamada extra e manter o LLM da resposta final:

```bash
export TUTOR_USE_INTENT_LLM="0"
```

Para usar a API da NVIDIA sem LM Studio:

```bash
export LLM_PROVIDER="nvidia"
export NVIDIA_BASE_URL="https://integrate.api.nvidia.com/v1"
export NVIDIA_API_KEY="sua-chave"
export NVIDIA_MODEL="meta/llama-3.1-8b-instruct"
```

Documente a escolha do modelo no relatório.

## Desenvolvimento na Fase 1 (contra o mock)

Desenvolva o tutor conectado ao **`agente_conteudo_mock`** do kit. Aponte o
cliente MCP do agente para o comando do mock em `agent/mcp_config.example.json`
(copie para `agent/mcp_config.json` e ajuste):

```bash
# subir o mock manualmente (opcional, para inspeção):
( cd ../kit-compatibilidade-tp3 && python -m agente_conteudo_mock )

# rodar o tutor:
python -m agent
```

O agente deve **descobrir os tópicos** via `list_topics` e se ajustar à
disciplina retornada — sem hard-coding de disciplina ou de servidor.

## Validação da Fase 1

```bash
# 1.4 — conformidade do contrato contra o mock (rode a partir do kit;
#        sem --target, usa o agente_conteudo_mock embutido):
( mkdir -p evaluation/generated )
( cd ../kit-compatibilidade-tp3 && \
  python -m check_contract --json "$OLDPWD/evaluation/generated/contract_report.json" )

# 1.3 — Suíte Estrutural (~10 itens, skill tutor-explica) com o mock como conteúdo:
#   registre os resultados em evaluation/structural/
```

Suíte padronizada de interação contra o mock:

```bash
python evaluation/mock_interaction/standard_interaction_suite.py
```

Com LM Studio real, que é o padrão esperado:

```bash
TUTOR_USE_LLM=1 \
LLM_PROVIDER=lmstudio \
LMSTUDIO_BASE_URL="http://localhost:1234/v1" \
LMSTUDIO_API_KEY="lm-studio" \
LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx" \
MOCK_INTERACTION_REPORT="evaluation/mock_interaction/lmstudio_interaction_report.json" \
python evaluation/mock_interaction/standard_interaction_suite.py
```

Suíte manual baseada nas entradas registradas em `Testes.md`, salvando relatório
separado:

```bash
TUTOR_USE_LLM=1 \
LLM_PROVIDER=lmstudio \
LMSTUDIO_BASE_URL="http://localhost:1234/v1" \
LMSTUDIO_API_KEY="lm-studio" \
LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx" \
python evaluation/mock_interaction/testes_md_interaction_suite.py
```

Suíte dedicada ao fluxo multi-turn da `tutor-revisa`:

```bash
TUTOR_USE_LLM=1 \
TUTOR_USE_INTENT_LLM=1 \
LLM_PROVIDER=lmstudio \
LMSTUDIO_BASE_URL="http://localhost:1234/v1" \
LMSTUDIO_API_KEY="lm-studio" \
LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx" \
python evaluation/mock_interaction/revisa_flow_suite.py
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
