# Relatório: refinamento de intenção e roteamento

Data: 2026-07-04

## Objetivo

Esta mudança fortalece a base de roteamento do tutor antes de novos refinamentos
pedagógicos. O foco foi garantir que cada interação ative a skill correta:

- `tutor-explica`: explicar, esclarecer, listar fontes e responder escopo.
- `tutor-revisa`: treinar, praticar, gerar perguntas ao aluno, dar dica e
  avaliar resposta de revisão.
- `tutor-simulado`: responder uma questão já fornecida pelo aluno em formato de
  prova.

O problema motivador era uma entrada como:

```text
eu gostaria de treinar esse assunto com 1 pergunta
```

Ela podia ser classificada como `tutor-simulado`, gerando uma saída inválida
como:

```text
Alternativa: Qual é a relação entre ...
Justificativa curta: ...
```

O comportamento esperado é iniciar `tutor-revisa` e produzir apenas uma pergunta.

## Mudanças implementadas

### `agent/intent.py`

Foram adicionadas regras determinísticas antes e depois da classificação por
LLM.

Novos comportamentos:

- Pedidos de treino/prática/pergunta gerada pelo tutor ativam
  `tutor-revisa/start_review`.
- `tutor-simulado` fica restrito a casos em que o aluno fornece uma questão
  respondível, por exemplo ENADE, questão discursiva ou alternativas `a)`/`b)`.
- O LLM de intenção não tem mais a palavra final em casos sensíveis; guardrails
  corrigem classificações perigosas.
- O import do cliente LLM passou a ser preguiçoso, permitindo testar o roteador
  determinístico sem dependências de provedor LLM.

Exemplos agora roteados para `tutor-revisa`:

```text
eu gostaria de treinar esse assunto com 1 pergunta
me faça uma pergunta sobre ciclo hidrológico
quero praticar precipitação
teste meu conhecimento sobre bacias
```

Exemplos mantidos em `tutor-simulado`:

```text
Modo ENADE: sobre ciclo hidrológico, a) envolve evaporação b) teoria musical
responda esta questão: a) precipitação b) teoria musical
questão discursiva: explique precipitação
```

### `agent/graph.py`

A validação de formato do `tutor-simulado` foi reforçada.

Agora uma resposta no formato:

```text
Alternativa: Qual é ...
```

é rejeitada, pois `Alternativa:` não deve conter uma pergunta. Isso evita que
uma saída com formato externo correto, mas papel pedagógico errado, passe pela
validação.

### Skills

Foram atualizadas as políticas documentadas em:

- `skills/tutor-simulado/SKILL.md`
- `skills/tutor-revisa/SKILL.md`

O contrato agora explicita que:

- `tutor-simulado` responde questões fornecidas pelo aluno.
- pedidos como `quero treinar`, `me faça uma pergunta` ou `1 pergunta sobre
  isso` pertencem à `tutor-revisa`.

### Avaliação estrutural

Foi ampliado:

```text
evaluation/structural/intent_classifier_smoke.py
```

Foi criado:

```text
evaluation/structural/routing_intent_smoke.py
```

Esse novo smoke testa a fronteira entre explicação, revisão ativa e simulado sem
depender de LLM real ou servidor MCP.

## Diferença de fluxo

Fluxo anterior:

```text
entrada do usuário
-> fallback determinístico
-> LLM de intenção pode sobrescrever
-> sanitize valida apenas valores conhecidos
-> skill escolhida
-> prompt e validação de formato
```

Fluxo novo:

```text
entrada do usuário
-> guardrails determinísticos fortes
-> LLM só atua quando não há caso sensível
-> guardrails pós-LLM corrigem classificação perigosa
-> skill escolhida
-> validação de formato e coerência mínima da skill
```

Mudança conceitual:

```text
Antes: o LLM podia decidir a skill em casos ambíguos.
Agora: regras de intenção definem limites; o LLM opera dentro desses limites.
```

## Como validar

Rodar na raiz do repositório:

```bash
python evaluation/structural/routing_intent_smoke.py
python evaluation/structural/intent_classifier_smoke.py
```

Resultado esperado:

```text
routing_intent_smoke ok
intent_classifier_smoke ok
```

Teste manual recomendado:

```text
Explique ciclo hidrológico
eu gostaria de treinar esse assunto com 1 pergunta
```

A segunda entrada deve ativar `tutor-revisa` e responder:

```text
Pergunta:
...
```

Não deve aparecer:

```text
Alternativa:
Justificativa curta:
```

## Limites restantes

Este refinamento corrige a base de roteamento, mas ainda não resolve sozinho:

- qualidade pedagógica das perguntas geradas;
- cálculo robusto de `topic_mastery`;
- detecção avançada de fora de escopo em revisão pendente;
- adaptação progressiva de dificuldade;
- avaliação quantitativa de domínio por cobertura dos critérios esperados.

Esses pontos devem ser tratados depois que o roteamento estiver estável.
