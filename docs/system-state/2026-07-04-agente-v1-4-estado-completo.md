# Estado Completo do Agente - agentV1.4

Data: 2026-07-04
Branch: estado local de trabalho

Este documento descreve o estado do agente tutor na versao 1.4. Ele atualiza o
snapshot `2026-07-03-agente-v1-3-estado-completo.md` com as mudancas feitas na
camada de intencao, roteamento, validacao de formato, suites de avaliacao e
uso correto da configuracao MCP real.

## 1. Resumo Executivo

O foco da versao 1.4 foi estabilizar a base de decisao do agente: detectar a
intencao do aluno, escolher a skill correta e preservar o contrato pedagogico de
cada modo.

A mudanca principal foi sair de um roteamento mais preso a listas de frases e
passar a uma organizacao por categorias conceituais internas. A interface publica
do roteador foi preservada:

```text
classify_intent(user_input, topics, session_context)
deterministic_intent(user_input, topics, session_context)
```

O agente continua agnostico de dominio. Nenhum conteudo academico deve ficar
hardcoded em `agent/`. Todo conteudo vem do MCP por:

```text
list_topics
corpus_query
get_chunk
```

Tambem foi corrigida a validacao das suites para usar `agent/mcp_config.json`,
e nao a configuracao de exemplo. Isso alinha a avaliacao ao modo real de
execucao local do projeto.

## 2. Principios Mantidos

### Agnosticidade de Conteudo

O agente nao embute conhecimento da disciplina no codigo. O codigo pode conter
contratos pedagogicos, regras de roteamento, formatacao e validacao, mas nao
deve conter fatos especificos sobre uma area.

O fallback deterministico de explicacao foi revisado para seguir esse principio:
ele usa apenas frases da evidencia recuperada e nao contem regras especificas
de um dominio.

### Separacao de Skills

As tres skills continuam sendo suficientes para o escopo atual:

```text
tutor-explica   explica conteudo com fontes
tutor-revisa    gera pergunta, da dica e avalia resposta do aluno
tutor-simulado  responde questao fornecida pelo aluno em modo prova
```

Nao foram criadas novas skills. O problema tratado em v1.4 era a escolha correta
entre skills, nao a falta de capacidade.

### Fronteira Revisa vs Simulado

A fronteira principal foi preservada e reforcada:

```text
Se o aluno pede para praticar, o tutor pergunta.
Se o aluno fornece uma questao, o tutor responde.
```

Essa distincao evita que pedidos como "quero testar meus conhecimentos" virem
respostas explicativas ou respostas de simulado.

## 3. Mudancas Principais desde v1.3

### 3.1 Roteamento por Categorias Conceituais

`agent/intent.py` agora organiza o roteamento deterministico em categorias
internas:

```text
explanation_request
active_review_request
review_answer
review_clarification
hint_request
cancel_review
exam_answer_request
```

Essas categorias sao mapeadas para o contrato ja usado pelo grafo:

| Categoria | Skill | Intent | Acao em revisao pendente |
| --- | --- | --- | --- |
| `explanation_request` | `tutor-explica` | `explain` | `new_request` se houver pendencia |
| `active_review_request` | `tutor-revisa` | `start_review` | `new_request` se houver pendencia |
| `review_answer` | `tutor-revisa` | `review_answer` | `answer` |
| `review_clarification` | `tutor-explica` | `review_clarification` | `clarification` |
| `hint_request` | `tutor-revisa` | `review_hint` | `hint` |
| `cancel_review` | `tutor-explica` | `cancel_review` | `cancel` |
| `exam_answer_request` | `tutor-simulado` | `simulado` | `new_request` se houver pendencia |

Isso torna o codigo mais legivel e reduz a necessidade de tratar cada frase do
usuario como uma excecao isolada.

### 3.2 Revisao Ativa por Familias de Linguagem

O reconhecimento de pedidos de revisao ativa foi ampliado por familias
semanticas:

```text
treino/pratica
exercicios
teste de conhecimento
pedido para o tutor gerar pergunta
quiz/sabatina
verificacao de aprendizado
```

Exemplos cobertos:

```text
quero praticar ...
me faca uma pergunta sobre ...
quero testar meus conhecimentos sobre ...
quero ver se aprendi ...
confere se eu sei ...
faz um quiz de ...
```

Todos esses casos devem cair em:

```text
tutor-revisa / start_review
```

### 3.3 Prompt do Classificador LLM Alinhado

O prompt do classificador LLM em `agent/intent.py` passou a explicitar as mesmas
categorias conceituais usadas no roteador deterministico.

O LLM ainda retorna:

```text
skill
intent
topic_hint
normalized_query
confidence
pending_review_action
```

Mas agora a instrucao deixa mais claro que pedidos de treino, pratica, pergunta,
quiz, teste de conhecimento ou verificacao de aprendizado devem ir para:

```text
tutor-revisa / start_review
```

### 3.4 Guardrails de Revisao Pendente

Foi reforcado o caso em que ha uma revisao pendente e o aluno faz um novo pedido
ou muda de assunto.

Problema encontrado com LLM real:

```text
Pergunta durante revisao pendente: "O que e ...?"
LLM classificava como explain, mas podia perder pending_review_action=new_request.
```

Correcao:

```text
Se o fallback deterministico detecta new_request durante revisao pendente,
essa acao prevalece sobre a acao sugerida pelo LLM.
```

Isso preserva o estado conversacional e evita tratar uma nova pergunta como
resposta da revisao anterior.

### 3.5 Validacao de Avaliacao em tutor-revisa

A validacao de formato em `agent/graph.py` foi ajustada para exigir:

```text
O que ajustar:
```

quando a resposta do aluno nao cobre os pontos esperados de uma pergunta de
revisao.

Se o LLM omitir essa secao em uma avaliacao incompleta, a resposta e considerada
fora do formato e cai no mecanismo de reparo/fallback.

Essa mudanca foi motivada por uma falha real da `standard_interaction_suite`
com LLM NVIDIA: o LLM avaliou uma resposta fraca, mas omitiu a secao de ajuste
que a interface pedagogica exige.

### 3.6 Fallback de Explicacao Revisado

O fallback deterministico em `agent/prompts.py` foi revisado.

Antes, ele gerava texto generico e pouco didatico:

```text
A fonte consultada indica que este ponto deve ser entendido...
Pense no conceito como uma relacao entre os elementos descritos...
```

Agora, o fallback:

- usa apenas evidencia recuperada;
- nao contem conteudo especifico de dominio;
- explica a ideia central com base na primeira frase da evidencia;
- usa a segunda frase da mesma evidencia como complemento, quando existir;
- mantem citacoes e fontes.

Importante: uma tentativa intermediaria introduziu hardcode de conteudo
academico no fallback. Isso foi removido. A versao final do fallback e
agnostica de dominio.

### 3.7 Suites Usam mcp_config.json

As suites de avaliacao foram atualizadas para usar:

```python
ContentMCPClient()
```

em vez de:

```python
ContentMCPClient("agent/mcp_config.example.json")
```

Com isso, elas respeitam o comportamento real do cliente:

```text
usa agent/mcp_config.json se existir;
usa agent/mcp_config.example.json apenas como fallback.
```

No ambiente local atual, `agent/mcp_config.json` aponta explicitamente para:

```text
C:/Users/gabri/Documents/MVP/.venv/Scripts/python.exe
```

Isso evita que o servidor MCP de mock seja iniciado com o Python global sem as
dependencias instaladas.

### 3.8 TemporaryDirectory em Windows

As suites que usam bancos SQLite temporarios passaram a criar diretórios com:

```python
tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
```

Motivo: em Windows, arquivos SQLite podem permanecer brevemente bloqueados no
momento em que o contexto tenta remover o diretorio temporario. Isso gerava
falhas de cleanup sem relacao com o comportamento do agente.

## 4. Arquivos Alterados Relevantes

### Codigo do agente

```text
agent/intent.py
agent/graph.py
agent/prompts.py
```

### Avaliacao

```text
evaluation/fixtures/routing_cases.json
evaluation/structural/test_intent_routing_cases.py
evaluation/structural/intent_classifier_smoke.py
evaluation/structural/routing_intent_smoke.py
evaluation/mock_interaction/standard_interaction_suite.py
evaluation/mock_interaction/revisa_flow_suite.py
```

Outras suites foram ajustadas para usar `ContentMCPClient()` e para tolerar
cleanup de diretorio temporario em Windows.

### Documentacao

```text
docs/intent-routing-improvement-plan.md
docs/intent-routing-change-report.md
docs/system-state/2026-07-04-agente-v1-4-estado-completo.md
```

## 5. Matriz de Roteamento

Foi criada a fixture:

```text
evaluation/fixtures/routing_cases.json
```

Ela contem 41 casos cobrindo:

```text
explicacao
revisao ativa
pedido de pergunta
treino/pratica
teste de conhecimento
quiz
verificacao de aprendizado
simulado objetivo
simulado discursivo
dica durante revisao pendente
"nao sei" durante revisao pendente
esclarecimento durante revisao pendente
novo pedido durante revisao pendente
cancelamento
resposta do aluno durante revisao pendente
```

O teste parametrizado correspondente e:

```text
evaluation/structural/test_intent_routing_cases.py
```

## 6. Validacoes Executadas

### Testes Deterministicos e Estruturais

```text
C:\Users\gabri\Documents\MVP\.venv\Scripts\python.exe -m pytest evaluation\structural\test_intent_routing_cases.py -q
41 passed

C:\Users\gabri\Documents\MVP\.venv\Scripts\python.exe evaluation\structural\intent_classifier_smoke.py
intent_classifier_smoke ok

C:\Users\gabri\Documents\MVP\.venv\Scripts\python.exe evaluation\structural\routing_intent_smoke.py
routing_intent_smoke ok
```

### Suite Padrao com LLM NVIDIA

Configuracao:

```text
LLM_PROVIDER=nvidia
TUTOR_USE_LLM=1
TUTOR_USE_INTENT_LLM=1
agent/mcp_config.json
```

Resultado:

```text
standard_interaction_suite ok
```

### Suite de Revisao com LLM NVIDIA

Configuracao:

```text
LLM_PROVIDER=nvidia
TUTOR_USE_LLM=1
TUTOR_USE_INTENT_LLM=1
agent/mcp_config.json
```

Resultado:

```text
revisa_flow_suite ok
```

### Validacao de Sintaxe

```text
py_compile ok
```

## 7. Observacoes sobre LLM NVIDIA

Durante a validacao houve intermitencia temporaria da API NVIDIA:

```text
APIConnectionError: Connection error
```

Depois, a API voltou a responder e as suites principais passaram. O agente
mantem fallback deterministico quando o LLM falha, mas as suites em modo LLM
podem reprovar se exigirem ausencia total de fallback.

## 8. Estado Atual de Confianca

### Confiavel

```text
roteamento deterministico
roteamento LLM com guardrails
fronteira revisa vs simulado
revisao pendente: dica, esclarecimento, resposta, cancelamento e novo pedido
uso de agent/mcp_config.json nas suites
fallback sem hardcode de conteudo
```

### Ainda deve ser acompanhado

```text
qualidade textual das respostas geradas por LLM
intermitencia de endpoint externo
crescimento da matriz de roteamento com frases reais
possiveis desvios de formato do LLM em respostas longas
```

## 9. Pendencias Recomendadas

1. Manter a matriz `routing_cases.json` como fonte de regressao para novas
   frases reais de alunos.
2. Registrar, se necessario, uma categoria diagnostica interna nos logs para
   facilitar auditoria de roteamento.
3. Revisar outputs textuais de LLM em cenarios longos, especialmente explicacoes
   e avaliacoes pedagogicas.
4. Evitar qualquer hardcode de conteudo academico em `agent/`.
5. Se novos agentes de conteudo forem conectados na Fase 2, validar que as
   suites continuam usando `agent/mcp_config.json` e nao paths de exemplo.

## 10. Decisao de Arquitetura

A versao 1.4 consolida a decisao de manter o agente como um tutor agnostico de
conteudo, com:

```text
conteudo vindo exclusivamente do MCP;
skills como contratos pedagogicos;
roteamento por categorias conceituais;
guardrails deterministico-estruturais;
LLM como gerador/classificador controlado, nao como unica fonte de verdade.
```

Essa base esta mais adequada para continuar refinando qualidade textual,
memoria pedagogica e avaliacao de respostas sem reabrir a arquitetura central
de roteamento a cada nova frase do usuario.
