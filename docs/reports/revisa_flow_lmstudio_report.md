# Testes do Fluxo tutor-revisa

Resultado geral: passou.
LLM ativo: False.
Provider: lmstudio.
Modelo: qwen2.5-7b-instruct-mlx.

## Resumo

| Cenário | Turnos | Resultado |
| --- | ---: | --- |
| inicio_revisao_sem_avaliacao_prematura | 1 | passou |
| resposta_parcial_conclui_revisao_com_cobranca_de_profundidade | 2 | passou |
| resposta_incompleta_conclui_revisao | 2 | passou |
| dica_mantem_revisao_pendente | 2 | passou |
| esclarecimento_mantem_revisao_pendente | 2 | passou |
| novo_assunto_cancela_revisao_pendente | 2 | passou |
| cancelamento_remove_revisao_pendente | 2 | passou |
| nova_revisao_substitui_pendencia | 2 | passou |
| pedido_revisao_com_typo_resolve_topico | 1 | passou |
| avaliacao_direta_sem_pendencia | 1 | passou |
| simulado_nao_consome_revisao_pendente | 2 | passou |

## inicio_revisao_sem_avaliacao_prematura

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```

## resposta_parcial_conclui_revisao_com_cobranca_de_profundidade

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
O ciclo hidrológico é o movimento contínuo da água, com evaporação, condensação, precipitação, infiltração e escoamento.
```

Skill: `tutor-revisa` | Intent: `review_answer` | Ação revisão: `answer`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
null
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Avaliação:
Sua resposta está parcialmente correta: você trouxe a definição geral e evaporação, mas ainda precisa incluir a energia solar e a gravidade.

O que você acertou:
Você incluiu a definição geral, evaporação, condensação, precipitação, infiltração e escoamento superficial.

O que ajustar:
Inclua também a energia solar e a gravidade.

Resposta esperada:
O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento.

Próximo passo:
Tente responder novamente trazendo a energia solar e a gravidade em uma resposta mais completa.

Material para revisar:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
```

Resultado do turno:

```text
passou
```

## resposta_incompleta_conclui_revisao

### Turno 1

Entrada:

```text
Quero revisar bacia hidrográfica
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `bacias-hidrograficas` / `Bacias Hidrográficas`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Explique, com suas palavras, o conceito de Bacias Hidrográficas.",
  "expected_points": [
    "Uma bacia hidrográfica é a área de captação natural da água da precipitação que converge o escoamento para um único ponto de saída",
    "o exutório",
    "É delimitada pelos divisores de água"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0005",
    "chunk-0006"
  ]
}
```

Chunks usados:

```text
chunk-0005, chunk-0006
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Bacias Hidrográficas.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
Não sei explicar direito.
```

Skill: `tutor-explica` | Intent: `review_clarification` | Ação revisão: `clarification`

Tópico resolvido: `bacias-hidrograficas` / `Bacias Hidrográficas`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Explique, com suas palavras, o conceito de Bacias Hidrográficas.",
  "expected_points": [
    "Uma bacia hidrográfica é a área de captação natural da água da precipitação que converge o escoamento para um único ponto de saída",
    "o exutório",
    "É delimitada pelos divisores de água"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0005",
    "chunk-0006"
  ]
}
```

Chunks usados:

```text
chunk-0005
```

Resposta:

```text
Resposta curta:
Uma bacia hidrográfica é a área de captação natural da água da precipitação que converge o escoamento para um único ponto de saída, o exutório. [S1]

Explicação:
A ideia central é: Uma bacia hidrográfica é a área de captação natural da água da precipitação que converge o escoamento para um único ponto de saída, o exutório. Um detalhe importante da mesma fonte é: É delimitada pelos divisores de água. [S1]

Exemplo:
Para conferir se entendeu, tente explicar a primeira frase com suas palavras e depois acrescente o detalhe complementar citado na fonte. Baseie sua resposta em [S1].

Fontes:
[S1] https://exemplo.org/hidrologia/bacia-conceito
```

Resultado do turno:

```text
passou
```

## dica_mantem_revisao_pendente

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
me dá uma dica
```

Skill: `tutor-revisa` | Intent: `review_hint` | Ação revisão: `hint`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Dica:
Comece pela ideia de movimento contínuo da água na terra. Depois conecte isso a evaporação e condensação, sem tentar listar tudo de uma vez.
```

Resultado do turno:

```text
passou
```

## esclarecimento_mantem_revisao_pendente

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
me relembra o que é hidrológico?
```

Skill: `tutor-explica` | Intent: `review_clarification` | Ação revisão: `clarification`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002, chunk-0006
```

Resposta:

```text
Resposta curta:
O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. [S1]

Explicação:
A ideia central é: O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. Um detalhe importante da mesma fonte é: A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento. [S1]

Exemplo:
Para conferir se entendeu, tente explicar a primeira frase com suas palavras e depois acrescente o detalhe complementar citado na fonte. Baseie sua resposta em [S1].

Fontes:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
[S3] https://exemplo.org/hidrologia/tempo-concentracao
```

Resultado do turno:

```text
passou
```

## novo_assunto_cancela_revisao_pendente

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
O que é precipitação?
```

Skill: `tutor-explica` | Intent: `explain` | Ação revisão: `new_request`

Tópico resolvido: `precipitacao` / `Precipitação`

Revisão pendente após o turno:

```json
null
```

Chunks usados:

```text
chunk-0003, chunk-0004
```

Resposta:

```text
Resposta curta:
A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade. [S1]

Explicação:
A ideia central é: A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade. Um detalhe importante da mesma fonte é: Os tipos principais são a precipitação convectiva, a orográfica e a frontal. [S1]

Exemplo:
Para conferir se entendeu, tente explicar a primeira frase com suas palavras e depois acrescente o detalhe complementar citado na fonte. Baseie sua resposta em [S1].

Fontes:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
[S2] https://exemplo.org/hidrologia/pluviometria
```

Resultado do turno:

```text
passou
```

## cancelamento_remove_revisao_pendente

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
cancela revisão
```

Skill: `tutor-explica` | Intent: `cancel_review` | Ação revisão: `cancel`

Tópico resolvido: `` / ``

Revisão pendente após o turno:

```json
null
```

Chunks usados:

```text
nenhum
```

Resposta:

```text
Revisão pendente cancelada. Posso continuar com outro tópico quando quiser.
```

Resultado do turno:

```text
passou
```

## nova_revisao_substitui_pendencia

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
quero revisar precipitação
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `new_request`

Tópico resolvido: `precipitacao` / `Precipitação`

Revisão pendente após o turno:

```json
{
  "topic": "precipitacao",
  "question": "Explique, com suas palavras, o conceito de Precipitação.",
  "expected_points": [
    "A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade",
    "Os tipos principais são a precipitação convectiva, a orográfica e a frontal"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0003",
    "chunk-0004"
  ]
}
```

Chunks usados:

```text
chunk-0003, chunk-0004
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Precipitação.
```

Resultado do turno:

```text
passou
```

## pedido_revisao_com_typo_resolve_topico

### Turno 1

Entrada:

```text
gostaria de revisar o conceito de preciptação
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `precipitacao` / `Precipitação`

Revisão pendente após o turno:

```json
{
  "topic": "precipitacao",
  "question": "Explique, com suas palavras, o conceito de Precipitação.",
  "expected_points": [
    "A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade",
    "Os tipos principais são a precipitação convectiva, a orográfica e a frontal"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0003",
    "chunk-0004"
  ]
}
```

Chunks usados:

```text
chunk-0003, chunk-0004
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Precipitação.
```

Resultado do turno:

```text
passou
```

## avaliacao_direta_sem_pendencia

### Turno 1

Entrada:

```text
Me avalie: não sei responder ciclo hidrológico
```

Skill: `tutor-explica` | Intent: `explain` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
null
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Resposta curta:
O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. [S1]

Explicação:
A ideia central é: O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. Um detalhe importante da mesma fonte é: A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento. [S1]

Exemplo:
Para conferir se entendeu, tente explicar a primeira frase com suas palavras e depois acrescente o detalhe complementar citado na fonte. Baseie sua resposta em [S1].

Fontes:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
```

Resultado do turno:

```text
passou
```

## simulado_nao_consome_revisao_pendente

### Turno 1

Entrada:

```text
Quero revisar ciclo hidrológico
```

Skill: `tutor-revisa` | Intent: `start_review` | Ação revisão: `none`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Pergunta:
Explique, com suas palavras, o conceito de Ciclo Hidrológico.
```

Resultado do turno:

```text
passou
```
### Turno 2

Entrada:

```text
Modo ENADE: sobre ciclo hidrológico, escolha a alternativa correta. a) envolve evaporação e precipitação b) é teoria musical
```

Skill: `tutor-simulado` | Intent: `simulado` | Ação revisão: `new_request`

Tópico resolvido: `ciclo-hidrologico` / `Ciclo Hidrológico`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Explique, com suas palavras, o conceito de Ciclo Hidrológico.",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial",
    "A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0001",
    "chunk-0002"
  ]
}
```

Chunks usados:

```text
chunk-0001, chunk-0002
```

Resposta:

```text
Alternativa: A

Justificativa curta:
A alternativa deve ser escolhida apenas se corresponder ao trecho: O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. [S1]

Fontes:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
```

Resultado do turno:

```text
passou
```
