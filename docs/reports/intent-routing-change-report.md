# Relatorio de mudancas: intencao e roteamento

Data: 2026-07-04

## Resumo

O plano de melhoria em `docs/intent-routing-improvement-plan.md` foi executado
de forma incremental, preservando as tres skills existentes e a interface
publica usada pelo grafo:

- `classify_intent(user_input, topics, session_context)`;
- `deterministic_intent(user_input, topics, session_context)`.

O objetivo foi reduzir o acoplamento entre frases especificas e escolha de
skill, mantendo os guardrails que ja estavam funcionando.

## Mudancas realizadas

### 1. Matriz de roteamento

Foi criada a fixture `evaluation/fixtures/routing_cases.json` com 41 casos de
roteamento. A matriz cobre:

- explicacao;
- revisao ativa;
- pedidos de pergunta;
- treino/pratica;
- teste de conhecimento;
- quiz;
- verificacao de aprendizado;
- simulado objetivo;
- simulado discursivo;
- dica durante revisao pendente;
- "nao sei" durante revisao pendente;
- esclarecimento durante revisao pendente;
- novo pedido durante revisao pendente;
- cancelamento;
- resposta do aluno durante revisao pendente.

### 2. Teste parametrizado

Foi criado `evaluation/structural/test_intent_routing_cases.py`.

Esse teste le a matriz de casos e valida o contrato de saida do roteador:

- `skill`;
- `intent`;
- `pending_review_action`;
- `topic_hint`, quando aplicavel.

### 3. Refatoracao interna do roteador

`agent/intent.py` agora separa a deteccao em categorias conceituais internas:

- `explanation_request`;
- `active_review_request`;
- `review_answer`;
- `review_clarification`;
- `hint_request`;
- `cancel_review`;
- `exam_answer_request`.

Essas categorias sao mapeadas de volta para o contrato ja usado pelo grafo:

| Categoria | Saida |
| --- | --- |
| `explanation_request` | `tutor-explica / explain` |
| `active_review_request` | `tutor-revisa / start_review` |
| `review_answer` | `tutor-revisa / review_answer` |
| `review_clarification` | `tutor-explica / review_clarification` |
| `hint_request` | `tutor-revisa / review_hint` |
| `cancel_review` | `tutor-explica / cancel_review` |
| `exam_answer_request` | `tutor-simulado / simulado` |

### 4. Revisao ativa por familias de linguagem

O reconhecimento de pedidos de revisao ativa foi ampliado para familias:

- treino/pratica;
- exercicios;
- teste de conhecimento;
- pedido para o tutor gerar pergunta;
- quiz/sabatina;
- verificacao de aprendizado, como "ver se aprendi" e "confere se eu sei".

Isso corrige a fragilidade observada em que variacoes naturais do aluno caiam
em `tutor-explica`.

### 5. Prompt do classificador LLM alinhado

O prompt do classificador de intencao agora explicita as mesmas categorias
conceituais usadas pelo roteador deterministico.

O LLM continua retornando o contrato antigo (`skill`, `intent`,
`pending_review_action`), mas passa a receber uma orientacao mais clara sobre
como mapear pedidos de pratica, teste, quiz e verificacao de aprendizado.

### 6. Guardrail reforcado com LLM real

Durante a validacao com `LLM_PROVIDER=nvidia`, foi identificado um caso em que
o LLM classificava corretamente a pergunta "O que e precipitacao?" como
explicacao, mas perdia a acao `pending_review_action=new_request` quando havia
uma revisao pendente de outro topico.

O guardrail foi reforcado: quando o fallback deterministico detecta novo pedido
durante revisao pendente, essa decisao prevalece sobre a acao sugerida pelo LLM.

### 7. Gatilhos duplicados removidos

As constantes `EXPLAIN_TRIGGERS`, `SIMULADO_TRIGGERS` e `REVISA_TRIGGERS` foram
removidas de `agent/graph.py`, porque o roteamento fica centralizado em
`agent/intent.py`.

## Impacto esperado

### Menos rigidez

O roteador deixa de depender apenas de frases literais como "teste meu
conhecimento" e passa a reconhecer familias de pedido.

### Mais clareza arquitetural

A decisao agora fica mais legivel:

```text
texto normalizado + contexto
-> categoria conceitual
-> skill/intent/action
-> guardrails existentes
```

### Menor risco de regressao

A matriz de 41 casos torna explicitas as fronteiras entre:

- explicar conteudo;
- iniciar revisao ativa;
- responder simulado;
- lidar com revisao pendente.

### Preservacao do trabalho existente

Nao foram criadas novas skills. As skills atuais continuam sendo a base:

- `tutor-explica`;
- `tutor-revisa`;
- `tutor-simulado`.

## Validacao realizada

Comandos executados com sucesso:

```text
python -m pytest evaluation\structural\test_intent_routing_cases.py -q
41 passed

python evaluation\structural\intent_classifier_smoke.py
intent_classifier_smoke ok

python evaluation\structural\routing_intent_smoke.py
routing_intent_smoke ok

python -m py_compile agent\intent.py evaluation\structural\test_intent_routing_cases.py
ok
```

Validacao com LLM real via NVIDIA:

```text
LLM_PROVIDER=nvidia
TUTOR_USE_LLM=1
TUTOR_USE_INTENT_LLM=1

Matriz de roteamento com classify_intent:
cases=41
intent_sources={'llm': 18, 'deterministic': 23}
llm intent routing cases ok

Teste integrado TutorLoop + MCP + NVIDIA:
integrated nvidia tutorloop ok
```

O teste integrado cobriu:

- saudacao;
- pedido "quero testar meus conhecimentos sobre precipitacao";
- geracao de pergunta por `tutor-revisa`;
- avaliacao de resposta do aluno;
- questao objetiva em `tutor-simulado`.

Tambem foi verificado que nao restaram referencias a:

```text
EXPLAIN_TRIGGERS
SIMULADO_TRIGGERS
REVISA_TRIGGERS
```

## Limitacao da validacao

Depois da revisao da configuracao, as avaliacoes passaram a usar
`agent/mcp_config.json`, nao mais `agent/mcp_config.example.json`. A config real
aponta explicitamente para:

```text
C:/Users/gabri/Documents/MVP/.venv/Scripts/python.exe
```

Tambem foram atualizadas as suites de avaliacao para instanciar
`ContentMCPClient()` sem forcar a config de exemplo. Assim, por padrao elas usam
`agent/mcp_config.json` e so caem no example se a config real nao existir.

Resultado das suites com `LLM_PROVIDER=nvidia`, `TUTOR_USE_LLM=1` e
`TUTOR_USE_INTENT_LLM=1`, usando `agent/mcp_config.json`:

```text
standard_interaction_suite ok
revisa_flow_suite ok
```

Em uma tentativa anterior, a `standard_interaction_suite.py` havia falhado por
intermitencia da API da NVIDIA:

```text
LLM indisponivel; resposta deterministica usada: Connection error.
```

Na nova rodada, a chamada curta para a NVIDIA respondeu `Ok`, a suite standard
passou sem fallbacks determinísticos e a `revisa_flow_suite.py` tambem passou.
Durante essa rodada foi reforcada a validacao de avaliacao em `tutor-revisa`:
quando a resposta do aluno nao cobre os pontos esperados, uma resposta do LLM
sem a secao `O que ajustar:` e considerada formato invalido e cai no reparo ou
fallback deterministico.

## Proximos passos recomendados

1. Manter as suites usando `ContentMCPClient()` para respeitar
   `agent/mcp_config.json`.
2. Expandir a matriz com exemplos reais coletados nas proximas interacoes.
3. Se necessario, adicionar um campo diagnostico opcional em logs para registrar
   a categoria conceitual detectada, sem alterar a resposta ao aluno.
