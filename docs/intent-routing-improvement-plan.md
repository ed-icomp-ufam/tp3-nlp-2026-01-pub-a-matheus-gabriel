# Plano de melhoria: intencao e roteamento

Data: 2026-07-04

## Objetivo

Melhorar a base de deteccao de intencao e escolha de skills sem descartar o
trabalho atual. O foco e reorganizar o que ja existe em camadas mais claras,
reduzindo acoplamento entre frases especificas e comportamento do agente.

O problema observado foi que pedidos como "quero testar meus conhecimentos
sobre precipitacao" podem aparecer de muitas formas naturais. Se cada variante
precisar virar uma nova string em uma lista, o roteador tende a ficar fragil,
dificil de explicar e dificil de evoluir.

## Estado atual

O fluxo atual passa por estas etapas principais:

1. `agent/graph.py` carrega topicos, memoria e contexto da sessao.
2. O no `route_skill` chama `classify_intent` em `agent/intent.py`.
3. `classify_intent` gera primeiro um fallback deterministico com
   `deterministic_intent`.
4. Algumas regras fortes podem retornar antes do LLM por
   `_hard_routing_guardrail`.
5. Se `TUTOR_USE_INTENT_LLM` estiver ativo, o LLM classifica a intencao em JSON.
6. O resultado do LLM passa por `_sanitize` e `_apply_routing_guardrails`.
7. O grafo usa `skill`, `intent`, `pending_review_action`, `topic_hint` e
   `normalized_input` para recuperar evidencias, montar prompt, gerar resposta,
   validar formato e atualizar memoria.

As skills existentes tem contratos razoavelmente claros:

- `tutor-explica`: explica conteudo e responde escopo/saudacoes/fontes.
- `tutor-revisa`: inicia revisao ativa, gera pergunta, da dica e avalia resposta.
- `tutor-simulado`: responde questao de prova/simulado fornecida pelo aluno.

## Pontos fortes

### Contratos pedagogicos ja existem

As skills tem uma separacao conceitual boa. A fronteira mais importante ja esta
descrita: `tutor-revisa` gera pergunta para o aluno; `tutor-simulado` responde
uma questao que o aluno trouxe.

### Ha fallback deterministico

O agente nao depende integralmente do LLM para rotear. Isso ajuda testes locais,
reprodutibilidade e comportamento minimo quando o LLM esta indisponivel.

### Ha guardrails contra confusoes criticas

O codigo ja evita alguns erros perigosos:

- pedido de treino nao deve virar `tutor-simulado`;
- dica durante revisao pendente deve ser `review_hint`;
- "nao sei" durante revisao pendente deve virar ajuda/explicacao;
- `tutor-simulado` e restringido quando o aluno nao trouxe questao respondavel;
- resposta de revisao pendente pode concluir o estado de revisao.

### Estado conversacional ja participa da decisao

O roteamento considera `pending_review`, `last_topic` e mensagens recentes. Isso
e essencial para distinguir resposta do aluno, pedido de dica, esclarecimento e
novo pedido.

### Existem testes de fronteira

As suites estruturais ja cobrem casos importantes entre explicacao, revisao
ativa e simulado. Isso e uma boa base para refatorar com seguranca.

## Pontos fracos

### Intencoes semanticas estao misturadas com frases

Funcoes como `_looks_like_practice_request` e `_looks_like_review_request`
misturam familias de intencao com substrings especificas. Isso resolve casos
pontuais, mas escala mal para linguagem natural.

Exemplo: "testar meus conhecimentos", "ver se aprendi", "faz um quiz",
"me sabatina", "confere se eu sei" sao variacoes da mesma intencao pedagogica.
Hoje elas podem exigir novas entradas manuais.

### Camadas de decisao nao estao explicitas no codigo

O desenho conceitual existe, mas aparece distribuido entre:

- `deterministic_intent`;
- `_hard_routing_guardrail`;
- `_apply_routing_guardrails`;
- prompt do classificador LLM;
- contratos das skills;
- validacoes em `graph.py`;
- testes.

Isso dificulta entender "quem decide o que" e aumenta risco de uma mudanca local
quebrar um comportamento de outra camada.

### `skill`, `intent` e `pending_review_action` ainda se sobrepoem

Esses tres campos sao uteis, mas algumas decisoes ficam duplicadas. Por exemplo,
`intent == start_review` implica `skill == tutor-revisa`, e durante revisao
pendente o mesmo texto pode significar `answer`, `clarification` ou
`new_request` dependendo do contexto.

O modelo mental correto ainda nao esta centralizado em uma tabela unica de
transicoes.

### Algumas regras sao amplas demais

`_looks_like_review_request` aceita marcadores como `teste` e `pergunt`. Isso
ajuda cobertura, mas pode gerar falso positivo se a palavra aparecer em outro
contexto. Por outro lado, algumas variacoes naturais ainda ficam fora.

### Gatilhos duplicados podem divergir

`agent/graph.py` ainda declara `EXPLAIN_TRIGGERS`, `SIMULADO_TRIGGERS` e
`REVISA_TRIGGERS`, enquanto `agent/intent.py` tem suas proprias regras. Mesmo
que esses gatilhos nao sejam centrais hoje, eles criam risco de divergencia
conceitual.

### O plano de testes ainda e pequeno para linguagem natural

Os testes atuais sao bons como smoke tests, mas nao funcionam ainda como matriz
ampla de exemplos positivos e negativos para cada intencao.

## Arquitetura alvo

A proposta e manter as skills atuais e reorganizar o roteamento em camadas:

```text
Mensagem do usuario
->
Normalizacao e contexto
->
Camada 1: regras fortes e estado conversacional
->
Camada 2: categorias semanticas de intencao
->
Camada 3: mapeamento categoria -> skill/intent/action
->
Camada 4: guardrails e validacao final
->
Grafo executa a skill
```

## Categorias semanticas propostas

Em vez de pensar primeiro em skill, o roteador deve reconhecer categorias de
pedido:

| Categoria | Significado | Destino esperado |
| --- | --- | --- |
| `greeting_or_scope` | Saudacao, escopo, fontes anteriores | resposta direta / `tutor-explica` |
| `explanation_request` | Aluno quer receber explicacao | `tutor-explica / explain` |
| `active_review_request` | Aluno quer praticar, revisar, ser testado ou receber pergunta | `tutor-revisa / start_review` |
| `review_answer` | Aluno respondeu uma pergunta pendente | `tutor-revisa / review_answer` |
| `hint_request` | Aluno pediu dica durante revisao | `tutor-revisa / review_hint` |
| `review_clarification` | Aluno pediu explicacao durante revisao pendente | `tutor-explica / review_clarification` |
| `cancel_review` | Aluno quer cancelar revisao pendente | `tutor-explica / cancel_review` |
| `exam_answer_request` | Aluno trouxe questao de prova para o tutor responder | `tutor-simulado / simulado` |
| `unknown_or_ambiguous` | Baixa confianca ou sem topico claro | pedir esclarecimento ou cair em explicacao segura |

## Fronteiras que devem permanecer

### Revisa vs Simulado

Regra principal:

```text
Se o aluno pede para praticar, o tutor pergunta.
Se o aluno fornece uma questao, o tutor responde.
```

Exemplos de `tutor-revisa / start_review`:

- "quero testar meus conhecimentos sobre precipitacao"
- "faz uma pergunta sobre bacias"
- "quero ver se aprendi ciclo hidrologico"
- "me pergunta algo desse assunto"
- "bora praticar"
- "faz um quiz de precipitacao"

Exemplos de `tutor-simulado / simulado`:

- "Modo ENADE: escolha a alternativa correta: a) ... b) ..."
- "responda esta questao: a) ... b) ..."
- "questao discursiva: explique precipitacao"

### Revisao pendente

Quando existe `pending_review`, a mensagem seguinte nao deve ser assumida
automaticamente como resposta. Ela pode ser:

- resposta do aluno;
- pedido de dica;
- pedido de esclarecimento;
- novo pedido de revisao;
- questao de simulado;
- cancelamento.

Esse comportamento atual deve ser preservado.

## Mudancas propostas

### Fase 1: documentar e congelar contrato atual

Criar uma matriz de roteamento com exemplos positivos e negativos por categoria.
Essa matriz deve virar fixture/teste, nao apenas documentacao.

Impacto esperado:

- facilita discutir comportamento sem ler todo o codigo;
- evita regressao em fronteiras ja resolvidas;
- deixa claro o que cada skill deve ou nao fazer.

### Fase 2: extrair categorias semanticas

Refatorar `agent/intent.py` para separar:

- deteccao de sinais fortes;
- classificacao de categoria semantica;
- mapeamento para `skill`, `intent` e `pending_review_action`;
- guardrails finais.

Sugestao de funcoes:

```python
def detect_strong_signal(text, session_context) -> RouteCategory | None:
    ...

def detect_semantic_category(text, topics, session_context) -> RouteCategory:
    ...

def map_category_to_route(category, topics, user_input, session_context) -> dict:
    ...

def validate_route(route, text, session_context) -> dict:
    ...
```

Impacto esperado:

- menos duplicacao entre fallback, LLM e guardrails;
- mais facilidade para adicionar variacoes sem mexer em varias partes;
- melhor leitura por quem nao tem experiencia com agentes.

### Fase 3: ampliar intencao de revisao ativa por familias

Substituir listas muito literais por familias de linguagem:

- treino/pratica;
- teste de conhecimento;
- geracao de pergunta;
- quiz/sabatina;
- verificacao de aprendizado;
- revisao ativa.

Isso ainda pode comecar deterministico, mas com nomes de funcoes orientados a
conceitos:

```python
def _looks_like_active_review_request(text: str) -> bool:
    return (
        _mentions_training(text)
        or _mentions_self_testing(text)
        or _asks_tutor_to_generate_question(text)
        or _mentions_quiz(text)
        or _mentions_learning_check(text)
    )
```

Impacto esperado:

- maior cobertura para linguagem natural;
- reducao da sensacao de remendo por frase;
- manutencao mais simples.

### Fase 4: alinhar LLM classifier ao mesmo contrato

O prompt do classificador LLM deve receber as mesmas categorias semanticas usadas
pelo roteador deterministico. A resposta do LLM pode continuar retornando
`skill`, `intent` e `pending_review_action`, mas internamente deve ser validada
contra a categoria.

Impacto esperado:

- o LLM ajuda com variacoes naturais;
- as regras fortes continuam protegendo casos criticos;
- o comportamento fica mais consistente entre modo com LLM e modo sem LLM.

### Fase 5: centralizar gatilhos e remover divergencias

Remover ou atualizar constantes duplicadas como `EXPLAIN_TRIGGERS`,
`SIMULADO_TRIGGERS` e `REVISA_TRIGGERS` em `agent/graph.py` se elas nao forem
mais usadas como fonte de verdade.

Impacto esperado:

- menos lugares para esquecer de atualizar;
- roteamento fica concentrado em `agent/intent.py`;
- contratos de skill continuam em `skills/*/SKILL.md`.

### Fase 6: criar suite de avaliacao de roteamento

Criar uma tabela de casos com colunas:

- `input`;
- `pending_review`;
- `expected_skill`;
- `expected_intent`;
- `expected_pending_review_action`;
- `expected_topic_hint`;
- `notes`.

Cobrir no minimo:

- saudacao;
- escopo;
- explicacao;
- pratica/revisao ativa;
- pedido de pergunta;
- quiz/teste de conhecimento;
- simulado com alternativas;
- simulado discursivo;
- resposta durante revisao pendente;
- dica durante revisao pendente;
- "nao sei" durante revisao pendente;
- pergunta de esclarecimento durante revisao pendente;
- mudanca de topico durante revisao pendente;
- cancelamento.

Impacto esperado:

- evolucao mais segura;
- menos medo de mexer no roteador;
- avaliacao mais proxima de linguagem real de aluno.

## Riscos e mitigacoes

### Risco: refatorar e quebrar comportamento ja bom

Mitigacao:

- criar a matriz de testes antes da refatoracao;
- manter `deterministic_intent` com a mesma interface publica;
- refatorar por dentro, nao mudar o grafo inicialmente.

### Risco: LLM classificar de forma instavel

Mitigacao:

- preservar regras fortes antes do LLM;
- validar saida do LLM depois;
- manter fallback deterministico;
- registrar `intent_source` para diagnostico.

### Risco: regras semanticas ficarem amplas demais

Mitigacao:

- usar exemplos negativos na suite;
- diferenciar "testar conhecimento" de "teste de software", por exemplo,
  usando contexto da disciplina e topicos;
- quando baixa confianca, pedir esclarecimento em vez de adivinhar.

### Risco: topico mal detectado

Mitigacao:

- manter `resolve_topic_context`;
- expandir testes com erros de digitacao;
- separar problema de "qual intencao?" do problema de "qual topico?".

## Criterios de aceite

Uma primeira melhoria deve ser considerada pronta quando:

- os testes atuais continuam passando;
- a matriz de roteamento cobre pelo menos 40 frases naturais;
- `tutor-revisa` e acionado para pedidos de pratica/teste/quiz/pergunta gerada;
- `tutor-simulado` so e acionado quando o aluno fornece questao respondavel;
- revisao pendente continua distinguindo resposta, dica, esclarecimento,
  cancelamento e novo pedido;
- a interface de `classify_intent` e `deterministic_intent` permanece compativel
  com `agent/graph.py`;
- o comportamento fica documentado o suficiente para ser explicado sem abrir o
  codigo inteiro.

## Sequencia recomendada

1. Criar `evaluation/fixtures/routing_cases.json` ou equivalente com a matriz de
   roteamento.
2. Criar um teste parametrizado que execute esses casos contra
   `deterministic_intent`.
3. Refatorar `agent/intent.py` internamente para categorias semanticas.
4. Rodar testes estruturais existentes e nova suite.
5. Ajustar prompt do LLM classifier para citar as mesmas categorias.
6. Fazer uma rodada de interacoes simuladas com linguagem natural variada.
7. So depois continuar refinando prompts, memoria e avaliacao pedagogica.

## Decisao de arquitetura

Nao criar novas skills neste momento. As tres skills atuais sao suficientes para
o escopo:

- explicar;
- revisar ativamente;
- responder questao de prova.

O problema principal nao e falta de skill, mas clareza e robustez na camada que
decide qual contrato pedagogico esta ativo em cada turno.
