# TP3 — Trilha A: Agente Tutor Acadêmico

Implementação do **Agente Tutor Acadêmico** da Trilha A do TP3 de NLP. O agente
é agnóstico de domínio: conduz a interação pedagógica e **consome conhecimento
exclusivamente via servidores MCP de conteúdo** (contrato da Seção 3.1). Não
traz conhecimento de disciplina embutido e **não faz coleta externa** (sem web
search / fetch).

Este repositório documenta o componente entregue, as skills disponíveis e os
artefatos necessários para reproduzir a validação local.

## Atribuição, licença e divulgação

- Disciplina: NLP / Processamento de Linguagem Natural, UFAM, edição 2026/01.
- Trabalho: TP3 — marketplace de agentes acadêmicos interoperáveis via MCP.
- Trilha: A — Agente Tutor Acadêmico.
- Autores: Gabriel Rafael e Matheus Henrique (A-G2).
- Professores: André Carvalho e Altigran da Silva.
- Licença: MIT, conforme [LICENSE](LICENSE).

Opt-in de divulgação: os autores autorizam a inclusão deste repositório no post
coletivo da disciplina no Medium. O repositório deve ser tornado público somente
após a divulgação das notas. Este projeto não republica enunciados completos do
ENADE; referências a provas oficiais devem ser feitas por citação e link para a
fonte oficial.

## Estrutura

```
agent/        loop conversacional, cliente MCP e memória do aluno
skills/       tutor-explica, tutor-simulado (obrigatórias) e tutor-revisa (bônus)
evaluation/   contrato, mock, suítes estruturais, conteúdo e interoperabilidade
manifest.json manifesto do componente (Seção 3.1)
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

## Fase 2: configuracao externa e smoke MCP

A Fase 2 usa configuracoes MCP externas para trocar o servidor de conteudo sem
sobrescrever `agent/mcp_config.json`. O tutor procura a variavel
`TUTOR_MCP_CONFIG`; se ela nao estiver definida, o comportamento da Fase 1 e
preservado (`agent/mcp_config.json` e fallback para `agent/mcp_config.example.json`).

Exemplos versionados:

```text
evaluation/interop/config/b_p7_gladson.example.json
evaluation/interop/config/b_p8_jaco.example.json
```

Crie uma copia local com caminhos da sua maquina dentro de
`evaluation/interop/config/local/`. Essa pasta e ignorada pelo Git.

PowerShell:

```powershell
New-Item -ItemType Directory -Force evaluation/interop/config/local
Copy-Item evaluation/interop/config/b_p7_gladson.example.json evaluation/interop/config/local/b_p7_gladson.json
Copy-Item evaluation/interop/config/b_p8_jaco.example.json evaluation/interop/config/local/b_p8_jaco.json
```

Edite os campos `command`, `args`, `cwd` e `env` somente por configuracao. Nao
inclua chaves de API. O transporte suportado nesta etapa e apenas `stdio`; os
servidores MCP sao iniciados automaticamente pelo cliente, entao nao e necessario
subir o servidor em outro terminal.

Para apontar o tutor para uma configuracao externa:

```powershell
$env:TUTOR_MCP_CONFIG = "evaluation/interop/config/local/b_p7_gladson.json"
python -m agent
```

Smoke test generico, sem LLM e sem Suite Estrutural:

```powershell
python -m evaluation.interop.smoke_test `
  --config "evaluation/interop/config/local/b_p7_gladson.json" `
  --partner-id "b_p7" `
  --query "balanco patrimonial ativo circulante" `
  --output "evaluation/interop/b_p7/smoke_test"
```

Para o B-P8:

```powershell
python -m evaluation.interop.smoke_test `
  --config "evaluation/interop/config/local/b_p8_jaco.json" `
  --partner-id "b_p8" `
  --query "limite continuidade derivada" `
  --output "evaluation/interop/b_p8/smoke_test"
```

O smoke grava:

- `result.json`
- `calls.jsonl`
- `summary.md`

Por seguranca, o runner nao sobrescreve artefatos existentes. Use `--force`
apenas para repetir um smoke local e descartavel. Nao execute smokes reais antes
de preparar os ambientes dos parceiros.

### Suite Estrutural Fase 2 - B-P7

Depois que o smoke real do B-P7 estiver aprovado, execute a Suite Estrutural em
uma memoria e logs separados da Fase 1:

```powershell
python -m evaluation.interop.run_structural `
  --config "evaluation/interop/config/local/b_p7_gladson.json" `
  --partner-id "b_p7" `
  --student-id "interop_b_p7_structural" `
  --output "evaluation/interop/b_p7/structural" `
  --memory "evaluation/interop/b_p7/structural/memory.sqlite" `
  --log-path "evaluation/interop/b_p7/structural/tutor_runs.jsonl"
```

O runner usa os 10 itens oficiais do Apendice A, na ordem, dentro da mesma
sessao conversacional e com a skill `tutor-explica`. Ele grava:

- `run.json`
- `responses.jsonl`
- `mcp_calls.jsonl`
- `evaluation_template.csv`
- `summary.md`

O arquivo `evaluation_template.csv` fica sem notas automaticas; a avaliacao
manual deve ser preenchida depois por avaliadores humanos.

### Suite de Conteudo ENADE - B-P7

O catalogo versionavel das questoes fica em:

```text
evaluation/interop/b_p7/content/questions.csv
```

Formato esperado:

```text
question_id,enade_year,question_number,question_type,official_url,official_answer,official_answer_reference,topic,included,notes
```

Use `question_type=multiple_choice` para objetivas e `question_type=discursive`
para discursivas. O catalogo nao deve conter o enunciado integral da questao.
Para questoes objetivas, preencha `official_answer`. Para discursivas, preencha
`official_answer_reference` com a referencia ao padrao oficial. Todas as questoes
incluidas precisam de `official_url`.

Os textos completos das questoes devem ficar apenas em arquivo local ignorado
pelo Git:

```text
evaluation/interop/b_p7/content/local/question_texts.json
```

Formato aceito:

```json
{
  "q2022_01": "Texto completo da questao, com alternativas quando houver.",
  "q2022_02": {
    "text": "Texto completo da questao discursiva."
  }
}
```

Depois de preencher entre 20 e 30 questoes incluidas no catalogo e seus textos
locais correspondentes, execute:

```powershell
python -m evaluation.interop.run_content `
  --config "evaluation/interop/config/local/b_p7_gladson.json" `
  --partner-id "b_p7" `
  --student-id "interop_b_p7_content" `
  --questions "evaluation/interop/b_p7/content/questions.csv" `
  --question-texts "evaluation/interop/b_p7/content/local/question_texts.json" `
  --output "evaluation/interop/b_p7/content/results" `
  --memory "evaluation/interop/b_p7/content/results/memory.sqlite" `
  --log-path "evaluation/interop/b_p7/content/results/tutor_runs.jsonl"
```

O runner grava `run.json`, `responses.jsonl`, `mcp_calls.jsonl`,
`objective_scores.csv`, `discursive_evaluation_template.csv`,
`citation_evaluation_template.csv` e `summary.md`. Os templates humanos ficam
vazios para preenchimento manual posterior.

## Validação da Fase 1

### Regressão unitária de roteamento

Este teste não é avaliação final do tutor: ele protege o classificador
determinístico de intenção contra regressões entre `tutor-explica`,
`tutor-simulado` e `tutor-revisa`.

```bash
.venv/bin/python -m pytest evaluation/structural/test_intent_routing_cases.py -q
```

### Contrato MCP

```bash
# check_contract contra o mock embutido do kit:
( mkdir -p evaluation/contract )
( cd ../kit-compatibilidade-tp3 && \
  "$OLDPWD/.venv/bin/python" -m check_contract \
    --json "$OLDPWD/evaluation/contract/check_contract_result.json" )
```

Artefatos finais esperados:

- `evaluation/contract/check_contract_result.json`
- `evaluation/contract/check_contract_summary.md`

### Suíte Estrutural com LLM real

```bash
TUTOR_USE_LLM=1 \
TUTOR_USE_INTENT_LLM=1 \
LLM_PROVIDER=lmstudio \
LMSTUDIO_BASE_URL="http://localhost:1234/v1" \
LMSTUDIO_API_KEY="lm-studio" \
LMSTUDIO_MODEL="qwen2.5-7b-instruct-mlx" \
APPENDIX_A_RUNS_PATH="evaluation/structural/appendix_a_runs.jsonl" \
APPENDIX_A_REPORT_PATH="evaluation/structural/appendix_a_report.json" \
APPENDIX_A_MARKDOWN_REPORT="evaluation/structural/appendix_a_report.md" \
APPENDIX_A_TUTOR_LOG_PATH="evaluation/structural/appendix_a_tutor_runs.jsonl" \
APPENDIX_A_CITATION_AUDIT_PATH="evaluation/structural/appendix_a_citation_audit.json" \
APPENDIX_A_TOOL_AUDIT_PATH="evaluation/structural/appendix_a_tool_audit.json" \
python evaluation/structural/appendix_a_suite.py
```

Artefatos finais esperados:

- `evaluation/structural/appendix_a_report.md`
- `evaluation/structural/appendix_a_report.json`
- `evaluation/structural/appendix_a_runs.jsonl`
- `evaluation/structural/appendix_a_citation_audit.json`
- `evaluation/structural/appendix_a_tool_audit.json`
- `evaluation/fixtures/routing_cases.json`

Logs brutos duplicados, como `evaluation/structural/appendix_a_tutor_runs.jsonl`
e `evaluation/structural/tutor_runs.jsonl`, permanecem ignorados. A evidência
final da Fase 1 é a Suíte Estrutural com LLM real registrada nos arquivos acima;
o teste de roteamento é apenas uma regressão unitária.

### Bônus: comparação entre modelos base

A comparação entre modelos deve ser gerada em `evaluation/model_comparison/`,
sem sobrescrever a evidência final de `evaluation/structural/`:

```bash
.venv/bin/python evaluation/model_comparison/run_model_comparison.py \
  --models qwen2.5-7b-instruct-mlx google/gemma-4-e4b

.venv/bin/python evaluation/model_comparison/summarize_model_comparison.py
```

O runner grava cada modelo em uma subpasta própria e o summarizer gera
`model_comparison_summary.md` e `model_comparison_summary.json`.

## O que entregar nesta fase (resumo — ver CHECKLIST.md)

- `agent/` com loop conversacional, cliente MCP e memória do aluno persistente.
- `skills/tutor-explica` e `skills/tutor-simulado` (obrigatórias); `tutor-revisa` é bônus.
- `manifest.json` preenchido e validado por `check_contract`.
- `evaluation/structural/` e `evaluation/contract/` com as evidências curadas da Fase 1.
- `evaluation/model_comparison/` com as evidências do bônus de comparação entre modelos.

A entrega final inclui `RELATORIO.pdf` na raiz e a análise consolidada dos
experimentos da Fase 2. Logs brutos duplicados permanecem fora do repositório;
ficam versionados apenas relatórios, auditorias, JSONL de execução curados e
scripts necessários para reprodução. Os diretórios `evaluation/content/` e
`evaluation/mock_integration/` documentam onde as respectivas evidências
estão organizadas.

Nas integrações obrigatórias B-P7 e B-P8, Gabriel Rafael executou o tutor pela
API da NVIDIA com `meta/llama-3.1-8b-instruct`. Na integração bônus B-G1,
Matheus Henrique executou localmente pelo LM Studio com
`qwen2.5-7b-instruct-mlx`. Os logs originais recuperados das execuções
obrigatórias foram versionados nos caminhos esperados após sanitização dos
campos que continham enunciados ENADE ou o texto integral dos chunks.

## Fase 2 — parceiro Cálculo II (B-G1)

O grupo B-G1 é formado por Nathã Barbosa de Souza Pinto e Cristiano Cardoso
Cavalcante Lima. Essa terceira conexão complementa os experimentos obrigatórios
com B-P7 (Gladson Souza de Araújo) e B-P8 (Jacó Miranda dos Santos).

O arquivo `agent/mcp_config.interop-calculo2.json` conecta o tutor ao servidor
MCP do parceiro `NathaBarbosa/tp3-trilha-b-calculo2`, desde que ele seja clonado
ao lado deste repositório:

```bash
git clone https://github.com/NathaBarbosa/tp3-trilha-b-calculo2.git ../tp3-trilha-b-calculo2
```

Selecione essa configuração sem alterar a usada na Fase 1:

```bash
export TUTOR_MCP_CONFIG="agent/mcp_config.interop-calculo2.json"
python -m agent
```

Registre a verificação mínima do contrato e do conteúdo recuperado:

```bash
TUTOR_MCP_CONFIG="agent/mcp_config.interop-calculo2.json" \
  .venv/bin/python evaluation/interop/run_mcp_smoke.py
```

Antes de registrar as suítes de interoperabilidade, valide que o parceiro
entrega texto nos chunks retornados por `corpus_query` e `get_chunk`. O clone
não versiona `data/chroma_index/` nem o conteúdo bruto; se o servidor retornar
o marcador de índice indisponível, o parceiro deve disponibilizar ou regenerar
o corpus congelado antes da avaliação. Não registre resultados ENADE ou da
Suíte Estrutural como evidência final sem conteúdo recuperável.

## Reprodutibilidade (Seção 7)

Decodificação determinística (`temperature=0`, *greedy*), seeds fixas, e a
configuração do cliente MCP versionada. Registre o `corpus_hash` do parceiro em
todas as execuções da fase de tutoria.
