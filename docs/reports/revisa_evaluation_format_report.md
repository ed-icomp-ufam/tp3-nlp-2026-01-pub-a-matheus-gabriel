# Relatório: avaliação mais profunda no tutor-revisa

Data: 2026-07-03

## Resumo

Este relatório registra o ajuste no bloco de avaliação do `tutor-revisa`.
A `Resposta esperada` deixou de ser uma lista curta de pontos e passou a exigir uma resposta-modelo mais completa, com definição, processos centrais e mecanismo/agentes quando a evidência trouxer esse conteúdo.

Contrato atual:

```text
Avaliação:
...

O que você acertou:
...

O que ajustar:
...

Resposta esperada:
...

Próximo passo:
...

Material para revisar:
[S1] ...
```

## Exemplos determinísticos

### Resposta parcial

Entrada:

```text
é o movimento contínuo da água com evaporação, condensação, precipitação e escoamento
```

Saída:

```text
Avaliação:
Sua resposta está parcialmente correta: você trouxe a definição geral e evaporação, mas ainda precisa incluir infiltração, escoamento superficial e a energia solar e a gravidade.

O que você acertou:
Você incluiu a definição geral, evaporação, condensação e precipitação.

O que ajustar:
Inclua também infiltração, escoamento superficial e a energia solar e a gravidade.

Resposta esperada:
O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento.

Próximo passo:
Tente responder novamente trazendo infiltração, escoamento superficial e a energia solar e a gravidade em uma resposta mais completa.

Material para revisar:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
```

### Resposta fraca

Entrada:

```text
é só chuva
```

Saída:

```text
Avaliação:
Sua resposta ainda precisa chegar ao ponto central sobre Ciclo Hidrológico.

O que você acertou:
Ainda não apareceu uma ideia correta suficiente para avaliar domínio do conceito.

O que ajustar:
Explique a definição geral e inclua evaporação e condensação.

Resposta esperada:
O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento.

Próximo passo:
Tente responder novamente trazendo a definição geral, evaporação e condensação em uma resposta mais completa.

Material para revisar:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
```

### Resposta completa

Entrada:

```text
é o movimento contínuo da água com evaporação, condensação, precipitação, infiltração e escoamento superficial, mantido pela energia solar e pela gravidade
```

Saída:

```text
Avaliação:
Sua resposta está correta e cobre o essencial sobre Ciclo Hidrológico.

O que você acertou:
Você incluiu a definição geral, evaporação, condensação, precipitação, infiltração e escoamento superficial e outros pontos centrais.

Resposta esperada:
O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento.

Próximo passo:
Você pode avançar para uma pergunta mais difícil sobre Ciclo Hidrológico.

Material para revisar:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
```

## Verificações

```bash
.venv/bin/python -m py_compile agent/prompts.py agent/graph.py evaluation/content/revisa_smoke.py
.venv/bin/python evaluation/content/revisa_smoke.py
.venv/bin/python evaluation/mock_interaction/standard_interaction_suite.py
.venv/bin/python evaluation/mock_interaction/revisa_flow_suite.py
```

Resultado esperado:

- A resposta parcial cobra pontos de profundidade, como agente/mecanismo, quando isso aparece na evidência.
- A resposta completa precisa cobrir definição, processos centrais e mecanismo/agentes.
- O contrato antigo (`Sua resposta foi comparada` / `pontos esperados`) não aparece nas saídas novas.
