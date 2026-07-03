# Testes do Fluxo tutor-revisa

Resultado geral: passou.
LLM ativo: True.
Provider: lmstudio.
Modelo: qwen2.5-7b-instruct-mlx.

## Resumo

| Cenário | Turnos | Resultado |
| --- | ---: | --- |
| inicio_revisao_sem_avaliacao_prematura | 1 | passou |
| resposta_correta_conclui_revisao | 2 | passou |
| resposta_incompleta_conclui_revisao | 2 | passou |
| dica_mantem_revisao_pendente | 2 | passou |
| esclarecimento_mantem_revisao_pendente | 2 | passou |
| novo_assunto_mantem_revisao_pendente | 2 | passou |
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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
```

Resultado do turno:

```text
passou
```

## resposta_correta_conclui_revisao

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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
Sua resposta foi comparada com a pergunta de revisão pendente e com os pontos esperados.

Pontos corretos:
Você cobriu: O ciclo hidrológico é o movimento contínuo da água na Terra; envolvendo evaporação; condensação; precipitação; infiltração e escoamento superficial.

Recomendação de revisão:
Mantenha esse resumo e avance para uma pergunta mais difícil sobre Ciclo Hidrológico quando quiser.

Material para revisar:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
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
  "question": "O que é uma bacia hidrográfica e como é definida?",
  "expected_points": [
    "Uma bacia hidrográfica é a área de captação natural da água da precipitação que converge o escoamento para um único ponto de saída",
    "o exutório"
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
Pergunta: O que é uma bacia hidrográfica e como é definida?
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
  "question": "O que é uma bacia hidrográfica e como é definida?",
  "expected_points": [
    "Uma bacia hidrográfica é a área de captação natural da água da precipitação que converge o escoamento para um único ponto de saída",
    "o exutório"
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
Uma bacia hidrográfica é a área onde a água das chuvas converge para um único ponto de saída.

Explicação:
Uma bacia hidrográfica é uma região geográfica onde todas as águas pluviais, inclusive rios e mananciais subterrâneos, fluem para um ponto comum, geralmente uma margem de rio ou o mar. Esta área é delimitada pelos divisores de água, que são as linhas imaginárias que separam a bacia hidrográfica em questão das outras.

Exemplo:
Imagine uma montanha com várias rios fluindo para ela. A área coberta por esses rios, incluindo a montanha e as terras adjacentes até onde a água pode fluir, formaria uma bacia hidrográfica. Se todos esses rios convergirem para um rio principal ou o mar, então essa área seria a bacia hidrográfica.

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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pense nos termos centrais da pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
O ciclo hidrológico é o movimento contínuo da água na Terra, incluindo evaporação, condensação, precipitação, infiltração e escoamento superficial.

Explicação:
O ciclo hidrológico é um processo natural que descreve a circulação da água na superfície terrestre, nos oceanos e no subsolo. Ele é impulsionado pela energia do sol e pela gravidade, criando um ciclo fechado que sustenta a vida na Terra. As principais etapas do ciclo incluem:

1. Evaporação: A água dos oceanos, rios, lagos e solos é transformada em vapor.
2. Condensação: O vapor se transforma em nuvens através da condensação.
3. Precipitação: A água cai na forma de chuva, neve ou gelo.
4. Infiltração: A água que não é absorvida imediatamente retorna ao solo ou aos rios.
5. Escoamento superficial: A água que escorre sobre a superfície do solo eventualmente chega aos rios e oceanos.

Fontes:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
[S3] https://exemplo.org/hidrologia/tempo-concentracao
```

Resultado do turno:

```text
passou
```

## novo_assunto_mantem_revisao_pendente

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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
{
  "topic": "ciclo-hidrologico",
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
chunk-0003, chunk-0004
```

Resposta:

```text
Resposta curta:
Precipitação é o processo pelo qual gotas de água caem da atmosfera, como chuva, neve ou granizo.

Explicação:
Precipitação é um componente crucial do ciclo hidrológico, ocorrendo quando o vapor d'água na atmosfera condensa e atinge tamanho suficiente para cair sob a ação da gravidade. Existem vários tipos de precipitação, incluindo precipitação convectiva (geralmente associada a tempestades), orográfica (ocorrendo quando ventos levam umidade contra uma montanha, fazendo com que ela caia como chuva) e frontal (ocorrendo quando massas de ar com temperaturas diferentes se encontram).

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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
  "question": "Quais são os principais tipos de precipitação mencionados no ciclo hidrológico?",
  "expected_points": [
    "A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade"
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
Pergunta: Quais são os principais tipos de precipitação mencionados no ciclo hidrológico?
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
  "question": "Quais são os principais tipos de precipitação mencionados no texto?",
  "expected_points": [
    "A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade"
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
Pergunta: Quais são os principais tipos de precipitação mencionados no texto?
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
O ciclo hidrológico envolve etapas como evaporação, condensação, precipitação, infiltração e escoamento.

Explicação:
O ciclo hidrológico é um processo natural que descreve o movimento contínuo da água na Terra. Ele inclui várias etapas: a evaporação, onde a água do solo e dos corpos hídricos é transformada em vapor; a condensação, onde o vapor se transforma em nuvens; a precipitação, como chuva ou neve, que retorna à superfície da Terra; a infiltração, onde parte da água penetra no solo; e o escoamento superficial, onde a água flui sobre a superfície. A energia solar e a gravidade são os principais agentes que impulsionam este ciclo.

Exemplo:
Imagine uma árvore no campo. Durante o dia, a água do solo é absorvida pelas raízes e transportada para as folhas. Lá, parte da água é liberada na atmosfera através do processo de transpiração. Esta água vaporizada se eleva e, com o frio, condensa-se formando nuvens. Posteriormente, pode precipitar como chuva, retornando ao solo e iniciando o ciclo novamente.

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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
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
  "question": "Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?",
  "expected_points": [
    "O ciclo hidrológico é o movimento contínuo da água na Terra",
    "envolvendo evaporação",
    "condensação",
    "precipitação",
    "infiltração e escoamento superficial"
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
