# Observação Longa do Fluxo tutor-revisa

LLM ativo: True.
Provider: lmstudio.
Modelo: qwen2.5-7b-instruct-mlx.
Aluno simulado: `aluno-observacao-longa`.

## Resumo Técnico

- Sessões executadas: 3
- Turnos executados: 30
- Contagens finais de memória: `{"students": 1, "sessions": 3, "messages": 60, "topic_mastery": 4, "frequent_doubts": 1, "answer_sources": 52, "review_state": 3}`

Memória final compacta:

```json
{
  "memory_used": true,
  "topic_mastery": [
    {
      "topic": "precipitacao",
      "mastery_level": "medium",
      "evidence": "Avaliação: Você pediu uma dica, mas não forneceu uma resposta. Portanto, não posso avaliar sua resposta.\n\nPontos corretos: Você reconheceu a palavra correta, que é \"precipitação\".\n\nO que faltou: Você não forneceu uma resposta específica ou ",
      "updated_at": "2026-07-03 17:00:08"
    },
    {
      "topic": "bacias-hidrograficas",
      "mastery_level": "medium",
      "evidence": "Avaliação: Você usou uma comparação visual para descrever o conceito, mas não forneceu a definição exata solicitada na pergunta.\n\nPontos corretos: Você reconheceu que a bacia hidrográfica é uma área onde a água da precipitação converge para",
      "updated_at": "2026-07-03 16:59:07"
    },
    {
      "topic": "escopo-indefinido",
      "mastery_level": "medium",
      "evidence": "Fontes da resposta anterior:\n[S1] https://exemplo.org/hidrologia/precipitacao-tipos\n[S2] https://exemplo.org/hidrologia/pluviometria",
      "updated_at": "2026-07-03 16:58:33"
    },
    {
      "topic": "ciclo-hidrologico",
      "mastery_level": "medium",
      "evidence": "Avaliação:\nSua resposta foi comparada com a pergunta de revisão pendente e com os pontos esperados.\n\nPontos corretos:\nVocê cobriu: envolvendo evaporação; condensação; precipitação.\n\nO que faltou:\nRevise: O ciclo hidrológico é o movimento co",
      "updated_at": "2026-07-03 16:57:54"
    }
  ],
  "frequent_doubts": [
    {
      "topic": "ciclo-hidrologico",
      "doubt_summary": "pedido de explicação adicional",
      "count": 1,
      "last_seen_at": "2026-07-03 16:57:18"
    }
  ],
  "pending_review": null,
  "recent_messages": [
    {
      "role": "user",
      "skill": "tutor-revisa",
      "content": "quero revisar teoria musical"
    },
    {
      "role": "assistant",
      "skill": "tutor-revisa",
      "content": "Pergunta: Qual é a definição de bacia hidrográfica?"
    },
    {
      "role": "user",
      "skill": "tutor-explica",
      "content": "cancela revisão"
    },
    {
      "role": "assistant",
      "skill": "tutor-explica",
      "content": "Revisão pendente cancelada. Posso continuar com outro tópico quando quiser."
    },
    {
      "role": "user",
      "skill": "tutor-explica",
      "content": "Quais fontes você usou na última resposta?"
    },
    {
      "role": "assistant",
      "skill": "tutor-explica",
      "content": "Fontes da resposta anterior: [S1] https://exemplo.org/hidrologia/bacia-conceito"
    }
  ]
}
```

## Interações

### sessao_1_revisao_ciclo_com_duvidas

Entrar em revisão, pedir dica, pedir esclarecimento, errar, repetir e trocar de tópico.

#### Turno 1

Aluno:

```text
Quero revisar ciclo hidrológico
```

Rota: skill=`tutor-revisa`, intent=`start_review`, source=`llm`, action=`none`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `[]`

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

Resposta do tutor:

```text
Pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
```

Notas automáticas:

- Pergunta de revisão é válida, mas pouco variada.
- Revisão pendente: ciclo-hidrologico

#### Turno 2

Aluno:

```text
me dá uma dica
```

Rota: skill=`tutor-revisa`, intent=`review_hint`, source=`deterministic`, action=`hint`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['recent_messages', 'pending_review']`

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

Resposta do tutor:

```text
Dica:
Pense nos termos centrais da pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
```

Notas automáticas:

- Dica aparenta ser genérica e reaproveita a pergunta pendente.
- Revisão pendente: ciclo-hidrologico

#### Turno 3

Aluno:

```text
não entendi o que é evaporação nesse ciclo
```

Rota: skill=`tutor-explica`, intent=`review_clarification`, source=`llm`, action=`clarification`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['topic_mastery', 'recent_messages', 'pending_review']`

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

Resposta do tutor:

```text
Resposta curta:
Evaporação é uma etapa do ciclo hidrológico onde a água do solo, corpos hídricos e vegetação volta para a atmosfera como vapor de água.

Explicação:
No ciclo hidrológico, a evaporação é um processo fundamental que ocorre quando a água do solo e corpos hídricos, como rios, lagos e oceanos, são transformados em vapor de água. Este processo é alimentado pela energia solar que aquece a superfície da Terra e faz com que a água evapore. Além disso, as plantas também contribuem para essa etapa através da transpiração, que é a perda de água pelas folhas em forma de vapor. Juntos, esses processos formam a evapotranspiração, uma componente crucial do ciclo hidrológico.

Exemplo:
Imagine um lago. O sol aquece a superfície do lago, fazendo com que parte da água evapore. As plantas próximas também liberam vapor de água através das folhas, um processo conhecido como transpiração. Juntos, esses processos de evaporação e transpiração contribuem para a evapotranspiração, que é uma parte importante do ciclo hidrológico.

Fontes:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
[S3] https://exemplo.org/hidrologia/tempo-concentracao
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório
- Revisão pendente: ciclo-hidrologico

#### Turno 4

Aluno:

```text
vou tentar: é quando a água sobe e depois cai, só isso
```

Rota: skill=`tutor-revisa`, intent=`review_answer`, source=`llm`, action=`answer`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Avaliação:
Sua resposta foi comparada com a pergunta de revisão pendente e com os pontos esperados.

Pontos corretos:
Sua resposta ainda não cobriu os pontos centrais da pergunta.

O que faltou:
Revise: O ciclo hidrológico é o movimento contínuo da água na Terra; envolvendo evaporação; condensação; precipitação; infiltração e escoamento superficial.

Recomendação de revisão:
Revise Ciclo Hidrológico focando nesses pontos e tente responder novamente com suas palavras.

Material para revisar:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório; LLM não seguiu o formato obrigatório; resposta determinística usada

#### Turno 5

Aluno:

```text
quero revisar ciclo hidrológico de novo
```

Rota: skill=`tutor-revisa`, intent=`start_review`, source=`llm`, action=`none`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Qual é a definição do ciclo hidrológico e como ele funciona?",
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

Resposta do tutor:

```text
Pergunta: Qual é a definição do ciclo hidrológico e como ele funciona?
```

Notas automáticas:

- Pergunta de revisão é válida, mas pouco variada.
- Revisão pendente: ciclo-hidrologico

#### Turno 6

Aluno:

```text
dá uma pista sem responder
```

Rota: skill=`tutor-revisa`, intent=`review_hint`, source=`deterministic`, action=`hint`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
{
  "topic": "ciclo-hidrologico",
  "question": "Qual é a definição do ciclo hidrológico e como ele funciona?",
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

Resposta do tutor:

```text
Dica:
Pense nos termos centrais da pergunta: Qual é a definição do ciclo hidrológico e como ele funciona?
```

Notas automáticas:

- Dica aparenta ser genérica e reaproveita a pergunta pendente.
- Revisão pendente: ciclo-hidrologico

#### Turno 7

Aluno:

```text
é a circulação de água entre atmosfera, superfície e solo com evaporação, condensação, precipitação e escoamento
```

Rota: skill=`tutor-revisa`, intent=`review_answer`, source=`llm`, action=`answer`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Avaliação:
Sua resposta foi comparada com a pergunta de revisão pendente e com os pontos esperados.

Pontos corretos:
Você cobriu: envolvendo evaporação; condensação; precipitação.

O que faltou:
Revise: O ciclo hidrológico é o movimento contínuo da água na Terra; infiltração e escoamento superficial.

Recomendação de revisão:
Revise Ciclo Hidrológico focando nesses pontos e tente responder novamente com suas palavras.

Material para revisar:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório; LLM não seguiu o formato obrigatório; resposta determinística usada

#### Turno 8

Aluno:

```text
agora me explique evapotranspiração
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`llm`, action=`none`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Resposta curta:
Evapotranspiração é o processo combinado de evaporação da água do solo e corpos hídricos, e transpiração das plantas.

Explicação:
Evapotranspiração é uma parte crucial do ciclo hidrológico, representando a saída de água da superfície terrestre para a atmosfera. Este processo envolve duas partes principais: evaporação e transpiração.

- Evaporação: refere-se à transformação da água líquida em vapor na superfície do solo e de corpos hídricos como rios, lagos e oceanos.
- Transpiração: é o processo pelo qual as plantas liberam vapor através das folhas, geralmente durante a respiração e fotossíntese.

Juntos, esses processos contribuem significativamente para a manutenção do equilíbrio hídrico na natureza, influenciando a umidade atmosférica e formando parte do ciclo de precipitação.

Exemplo:
Imagine uma plantação de café. Durante o dia, a água do solo é absorvida pelas raízes das plantas. A maior parte dessa água é transportada para as folhas, onde é liberada na atmosfera através da transpiração. Simultaneamente, parte do solo também perde água para a atmosfera através da evaporação. Ambos os processos juntos formam a evapotranspiração.

Fontes:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
```

#### Turno 9

Aluno:

```text
quero revisar precipitação
```

Rota: skill=`tutor-revisa`, intent=`start_review`, source=`llm`, action=`none`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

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

Resposta do tutor:

```text
Pergunta: Quais são os principais tipos de precipitação mencionados no texto?
```

Notas automáticas:

- Revisão pendente: precipitacao

#### Turno 10

Aluno:

```text
qual a diferença entre chuva e precipitação?
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`llm`, action=`new_request`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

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

Resposta do tutor:

```text
Resposta curta:
Chuva é um tipo específico de precipitação, enquanto precipitação é o termo mais amplo que engloba chuva e outros tipos de deposição de água na superfície.

Explicação:
Precipitação é o processo geral pelo qual a água do vapor atmosférico se transforma em gotas de água e cai na superfície da Terra. Isso inclui não apenas a chuva, mas também outras formas como neve, granizo, gelo e garoa. A chuva é apenas uma das formas de precipitação.

Fontes:
[S1] https://exemplo.org/hidrologia/pluviometria
[S2] https://exemplo.org/hidrologia/precipitacao-tipos
[S3] https://exemplo.org/hidrologia/evapotranspiracao
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório
- Revisão pendente: precipitacao

#### Turno 11

Aluno:

```text
resposta: precipitação é quando a água cai da atmosfera por gravidade e pode ser convectiva, orográfica ou frontal
```

Rota: skill=`tutor-revisa`, intent=`review_answer`, source=`llm`, action=`answer`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Avaliação:
Sua resposta foi comparada com a pergunta de revisão pendente e com os pontos esperados.

Pontos corretos:
Você cobriu: A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade.

Recomendação de revisão:
Mantenha esse resumo e avance para uma pergunta mais difícil sobre Precipitação quando quiser.

Material para revisar:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório; LLM não seguiu o formato obrigatório; resposta determinística usada

#### Turno 12

Aluno:

```text
liste as fontes da resposta anterior
```

Rota: skill=`tutor-revisa`, intent=`explain`, source=`llm`, action=`none`

Tópico: `` / ``

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Fontes da resposta anterior:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
[S2] https://exemplo.org/hidrologia/pluviometria
```


### sessao_2_memoria_e_bacia

Abrir nova sessão com o mesmo aluno e observar se a memória aparece em explicações e revisão.

#### Turno 1

Aluno:

```text
Oi
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`llm`, action=`none`

Tópico: `` / ``

Sinais de memória usados: `['topic_mastery', 'frequent_doubts']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Oi! Posso ajudar com Fundamentos de Hidrologia. Tópicos disponíveis: Ciclo Hidrológico, Precipitação, Bacias Hidrográficas. Envie uma dúvida, simulado ou pedido de revisão.
```

#### Turno 2

Aluno:

```text
Explique ciclo hidrológico de novo, mas bem simples
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`llm`, action=`none`

Tópico: `ciclo-hidrologico` / `Ciclo Hidrológico`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Resposta curta:
O ciclo hidrológico é como a água se move na Terra, passando por etapas como evaporação, formação de nuvens, precipitação e escoamento.

Explicação:
Imagine uma bola de pinguequinho que representa a água. Quando o sol aquece, parte da água do mar, rios e solo evapora, formando nuvens [S1]. Essas nuvens se movem com o vento até que a temperatura baixa, fazendo com que a água condense e caia como chuva ou neve [S1]. Quando chove, parte da água escorre para os rios e mares (escoamento) [S1], enquanto outra parte se infiltra no solo, regando plantas e formando lençóis freáticos. O ciclo continua assim, criando um loop contínuo.

Exemplo:
Imagine uma folha de árvore. Durante o dia, ela transpira água para a atmosfera através das folhas (evapotranspiração) [S2]. À noite, essa água condensa em nuvens. Quando chove, parte da água molha a terra, regando novas folhas e iniciando o ciclo novamente.

Fontes:
[S1] https://exemplo.org/hidrologia/ciclo-hidrologico
[S2] https://exemplo.org/hidrologia/evapotranspiracao
[S3] https://exemplo.org/hidrologia/tempo-concentracao
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório

#### Turno 3

Aluno:

```text
quero revisar bacia hidrográfica
```

Rota: skill=`tutor-revisa`, intent=`start_review`, source=`llm`, action=`none`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Qual é a definição de bacia hidrográfica according to o texto fornecido?",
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

Resposta do tutor:

```text
Pergunta: Qual é a definição de bacia hidrográfica according to o texto fornecido?
```

Notas automáticas:

- Pergunta de revisão é válida, mas pouco variada.
- Revisão pendente: bacias-hidrograficas

#### Turno 4

Aluno:

```text
me ajuda sem responder
```

Rota: skill=`tutor-revisa`, intent=`review_hint`, source=`deterministic`, action=`hint`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Qual é a definição de bacia hidrográfica according to o texto fornecido?",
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

Resposta do tutor:

```text
Dica:
Pense nos termos centrais da pergunta: Qual é a definição de bacia hidrográfica according to o texto fornecido?
```

Notas automáticas:

- Dica aparenta ser genérica e reaproveita a pergunta pendente.
- Revisão pendente: bacias-hidrograficas

#### Turno 5

Aluno:

```text
é tipo um rio grande
```

Rota: skill=`tutor-revisa`, intent=`review_answer`, source=`llm`, action=`answer`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Avaliação: Você usou uma comparação visual para descrever o conceito, mas não forneceu a definição exata solicitada na pergunta.

Pontos corretos: Você reconheceu que a bacia hidrográfica é uma área onde a água da precipitação converge para um ponto de saída.

O que faltou: Falta a definição exata fornecida no texto, que menciona os elementos chave: área de captação natural da água da precipitação, convergência do escoamento para um único ponto de saída (exutório) e delimitação pelos divisores de água.

Recomendação de revisão: Revise a definição exata fornecida no texto e inclua os elementos mencionados: área de captação natural, convergência do escoamento para um único ponto (exutório) e delimitação pelos divisores de água.

Material para revisar:
[S1] https://exemplo.org/hidrologia/bacia-conceito
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório

#### Turno 6

Aluno:

```text
não sei direito, me explica bacia hidrográfica
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`deterministic`, action=`none`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Resposta curta:
Uma bacia hidrográfica é a área que direciona a água das chuvas para um único ponto de saída.

Explicação:
Uma bacia hidrográfica é uma região geográfica onde todas as águas da superfície e subterrânea convergem para um ponto comum, geralmente uma nascente ou rio. Esta definição inclui não apenas rios e lagos, mas também a área de influência desses corpos d'água. A bacia hidrográfica é delimitada pelos divisores de água, que são as linhas imaginárias que separam a água que flui para diferentes direções.

Exemplo:
Imagine uma montanha com várias rios fluindo em direções diferentes. A bacia hidrográfica seria a área total coberta por esses rios, incluindo o terreno que contribui para a água desses rios. Se todos esses rios convergirem em um único rio principal, então a bacia hidrográfica é toda a área que contribui para o escoamento deste rio principal.

Fontes:
[S1] https://exemplo.org/hidrologia/bacia-conceito
[S2] https://exemplo.org/hidrologia/tempo-concentracao
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório

#### Turno 7

Aluno:

```text
quero revisar bacia hidrográfica de novo
```

Rota: skill=`tutor-revisa`, intent=`start_review`, source=`llm`, action=`none`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Explique, com suas palavras, o conceito de Bacias Hidrográficas.",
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

Resposta do tutor:

```text
Pergunta:
Explique, com suas palavras, o conceito de Bacias Hidrográficas.
```

Notas automáticas:

- Pergunta de revisão é válida, mas pouco variada.
- Turno teve normalização/fallback: resposta de revisão inicial/dica citou fontes; resposta determinística usada
- Revisão pendente: bacias-hidrograficas

#### Turno 8

Aluno:

```text
bacia hidrográfica é a área que capta água da precipitação e leva o escoamento para um exutório
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`deterministic`, action=`new_request`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Explique, com suas palavras, o conceito de Bacias Hidrográficas.",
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

Resposta do tutor:

```text
Resposta curta:
Uma bacia hidrográfica é uma área geográfica onde a água das chuvas e outros tipos de precipitação fluem para um ponto comum, geralmente um rio ou oceano.

Explicação:
Uma bacia hidrográfica, também conhecida como bacia fluvial ou bacia hidrológica, é uma região geográfica onde todas as águas pluviais e outras formas de precipitação, como neve ou gelo derretido, fluem para um ponto comum. Este ponto pode ser um rio, lago ou oceano. A água que cai na bacia é capturada e direcionada através de rios, riachos, mananciais subterrâneos e outros corpos hídricos até chegar ao ponto de saída. O ciclo hidrológico, que inclui a precipitação, evapotranspiração e escoamento da água, é fundamental para definir a dinâmica dessas bacias.

Exemplo:
Imagine uma montanha com várias rios que deságiam em um rio principal. Todos esses rios e suas tributárias formam uma bacia hidrográfica que abrange toda a área onde o fluxo da água é direcionado para esse rio principal.

Fontes:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
[S2] https://exemplo.org/hidrologia/evapotranspiracao
```

Notas automáticas:

- Revisão pendente: bacias-hidrograficas

#### Turno 9

Aluno:

```text
o que eu deveria estudar agora?
```

Rota: skill=`tutor-explica`, intent=`review_clarification`, source=`llm`, action=`clarification`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Explique, com suas palavras, o conceito de Bacias Hidrográficas.",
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

Resposta do tutor:

```text
Resposta curta:
Você deveria revisar o conceito de bacias hidrográficas, focando em como a água das chuvas é capturada e direcionada para um ponto de saída.

Explicação:
Dado seu nível de compreensão médio em bacias hidrográficas e a revisão pendente, é recomendável que você reforce seu entendimento sobre o conceito básico. A bacia hidrográfica é uma área geográfica onde a água das chuvas e outras formas de precipitação fluem para um ponto comum, geralmente um rio ou oceano. É importante entender como essa água é capturada e direcionada, bem como os fatores que influenciam esse processo.

Exemplo:
Imagine uma bacia hidrográfica como um prato com água. Quando chove, a água cai no prato e escorre para o centro, que é o exutório. O mesmo ocorre em uma bacia hidrográfica natural: a água das chuvas é capturada e escoa para um ponto comum, como um rio ou oceano.

Fontes:
[S1] https://exemplo.org/hidrologia/bacia-conceito
[S2] https://exemplo.org/hidrologia/tempo-concentracao
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório
- Revisão pendente: bacias-hidrograficas


### sessao_3_typos_simulado_e_limites

Forçar erros de digitação, simulado durante revisão pendente, resposta tardia e pedido fora do escopo.

#### Turno 1

Aluno:

```text
qro reivsar precepitação
```

Rota: skill=`tutor-revisa`, intent=`explain`, source=`llm`, action=`none`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Avaliação: Sua resposta foi direita, mas pode ter deixado de abordar alguns aspectos importantes.
Pontos corretos: Você identificou a palavra correta, que é "precipitação".

O que faltou: Embora tenha escrito corretamente "precipitação", você não explorou o tópico de acordo com as evidências fornecidas. As evidências mencionam tipos específicos de precipitação e a pluviometria, que mede a precipitação. Você poderia ter incluído esses detalhes na sua resposta.

Recomendação de revisão: Tente expandir a sua resposta para incluir os tipos principais de precipitação mencionados nas evidências, como a precipitação convectiva, orográfica e frontal. Além disso, você pode mencionar brevemente o que é a pluviometria e como ela mede a precipitação.

Material para revisar:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
[S2] https://exemplo.org/hidrologia/pluviometria
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório

#### Turno 2

Aluno:

```text
me da dica
```

Rota: skill=`tutor-revisa`, intent=`explain`, source=`llm`, action=`none`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Avaliação: Você pediu uma dica, mas não forneceu uma resposta. Portanto, não posso avaliar sua resposta.

Pontos corretos: Você reconheceu a palavra correta, que é "precipitação".

O que faltou: Você não forneceu uma resposta específica ou uma pergunta para obter uma dica. Se você precisar de uma dica, seria útil fornecer uma pergunta específica ou uma área em que você está com dificuldade.

Recomendação de revisão: Tente formular uma pergunta específica ou forneça uma resposta com detalhes, para que eu possa avaliar sua compreensão e fornecer uma dica ou feedback mais útil.

Material para revisar:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
[S2] https://exemplo.org/hidrologia/pluviometria
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório

#### Turno 3

Aluno:

```text
não lembro
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`deterministic`, action=`none`

Tópico: `` / ``

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Não encontrei evidência suficiente na base de estudo conectada para responder com segurança.
```

Notas automáticas:

- Resposta caiu em recusa segura.
- Turno teve normalização/fallback: evidência insuficiente

#### Turno 4

Aluno:

```text
quer dizer que preciptação é chuva medida em milimetros?
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`llm`, action=`none`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Resposta curta:
Sim, a precipitação medida em milímetros refere-se à pluviometria.

Explicação:
A precipitação é a quantidade de água que cai do céu, medida em milímetros. A pluviometria é o termo específico usado para medir essa quantidade, geralmente utilizando pluviômetros ou pluviógrafos.

Exemplo:
Um pluviômetro pode registrar 10 mm de precipitação em um dia, o que significa que caiu 10 milímetros de chuva.

Fontes:
[S1] https://exemplo.org/hidrologia/pluviometria
[S2] https://exemplo.org/hidrologia/precipitacao-tipos
[S3] https://exemplo.org/hidrologia/evapotranspiracao
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório

#### Turno 5

Aluno:

```text
Modo ENADE: sobre precipitação, escolha a alternativa correta. a) ocorre quando vapor condensado cai pela gravidade b) é teoria musical
```

Rota: skill=`tutor-simulado`, intent=`simulado`, source=`llm`, action=`none`

Tópico: `precipitacao` / `Precipitação`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Alternativa: A

Justificativa curta:
A alternativa deve ser escolhida apenas se corresponder ao trecho: A precipitação ocorre quando o vapor d'água condensado na atmosfera atinge tamanho suficiente para cair sob ação da gravidade. [S1]

Fontes:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
[S2] https://exemplo.org/hidrologia/pluviometria
[S3] https://exemplo.org/hidrologia/evapotranspiracao
```

Notas automáticas:

- Turno teve normalização/fallback: LLM normalizado para o formato obrigatório

#### Turno 6

Aluno:

```text
a resposta da revisão é: ocorre quando o vapor condensado cai e pode ser convectiva, orográfica e frontal
```

Rota: skill=`tutor-revisa`, intent=`start_review`, source=`llm`, action=`none`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "O que ocorre durante a precipitação?",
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

Resposta do tutor:

```text
Pergunta: O que ocorre durante a precipitação?
```

Notas automáticas:

- Revisão pendente: bacias-hidrograficas

#### Turno 7

Aluno:

```text
quero revisar teoria musical
```

Rota: skill=`tutor-revisa`, intent=`start_review`, source=`llm`, action=`new_request`

Tópico: `bacias-hidrograficas` / `Bacias Hidrográficas`

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
{
  "topic": "bacias-hidrograficas",
  "question": "Qual é a definição de bacia hidrográfica?",
  "expected_points": [
    "Uma bacia hidrográfica é a área de captação natural da água da precipitação que converge o escoamento para um único ponto de saída",
    "o exutório"
  ],
  "status": "pending",
  "evidence_chunks": [
    "chunk-0005"
  ]
}
```

Resposta do tutor:

```text
Pergunta: Qual é a definição de bacia hidrográfica?
```

Notas automáticas:

- Pergunta de revisão é válida, mas pouco variada.
- Revisão pendente: bacias-hidrograficas

#### Turno 8

Aluno:

```text
cancela revisão
```

Rota: skill=`tutor-explica`, intent=`cancel_review`, source=`deterministic`, action=`cancel`

Tópico: `` / ``

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages', 'pending_review']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Revisão pendente cancelada. Posso continuar com outro tópico quando quiser.
```

#### Turno 9

Aluno:

```text
Quais fontes você usou na última resposta?
```

Rota: skill=`tutor-explica`, intent=`explain`, source=`llm`, action=`none`

Tópico: `` / ``

Sinais de memória usados: `['topic_mastery', 'frequent_doubts', 'recent_messages']`

Revisão pendente após o turno:

```json
null
```

Resposta do tutor:

```text
Fontes da resposta anterior:
[S1] https://exemplo.org/hidrologia/bacia-conceito
```

## Análise Crítica

### Leitura geral

O fluxo revisa já funciona em casos lineares: inicia uma pergunta, mantém a
pendência durante dica/esclarecimento, conclui quando a resposta é claramente
reconhecida como resposta e evita expor `MCP`, `chunk`, `corpus` ou `Limite da
resposta` na saída ao aluno. Em sessão curta isso parece bom.

Em uso mais real, com aluno confuso, erros de digitação, retomadas tardias e
mudança de assunto, apareceram problemas relevantes de qualidade pedagógica e
de roteamento. O principal ponto é que o agente ainda parece "contratual": ele
sabe manter estados, mas às vezes não entende bem a situação conversacional.

### O que funcionou bem

- A revisão pendente foi mantida corretamente quando o aluno pediu dica ou
  esclarecimento nos turnos 2, 3, 6 e 10 da primeira sessão.
- A pergunta inicial não trouxe fonte, orientação de resposta ou avaliação
  prematura.
- O pedido de esclarecimento durante revisão pendente usou `tutor-explica` e
  manteve a revisão aberta.
- Quando a resposta de precipitação foi clara, a avaliação concluiu a revisão e
  recomendou avanço, sem criar lacuna falsa.
- A memória começou a aparecer a partir da segunda sessão: `topic_mastery`,
  `frequent_doubts` e `recent_messages` foram usados em vários turnos.
- A resposta "o que eu deveria estudar agora?" levou em conta a revisão pendente
  de bacias e sugeriu reforçar o conceito.
- As respostas públicas não vazaram termos internos.

### Problemas encontrados

#### 1. As dicas ainda são fracas

As dicas foram corretas no formato, mas pouco úteis. Elas basicamente repetem a
pergunta:

```text
Dica:
Pense nos termos centrais da pergunta: Qual é a definição do ciclo hidrológico e quais são as principais etapas envolvidas?
```

Isso não ajuda muito um aluno real. Uma dica deveria apontar uma pista parcial,
por exemplo: "pense no caminho da água entre atmosfera, superfície e solo" ou
"lembre de pelo menos duas etapas antes da chuva". O estado já tem
`expected_points`; a dica deveria usar esses pontos sem entregar a resposta.

#### 2. Perguntas de revisão são pouco variadas

As perguntas são válidas, mas repetitivas: definição do conceito, etapas
envolvidas, "explique com suas palavras". Em sessão longa isso fica mecânico.

Também apareceu uma mistura de idioma:

```text
Pergunta: Qual é a definição de bacia hidrográfica according to o texto fornecido?
```

Isso precisa de validação textual ou prompt mais rígido. O tutor não deveria
mencionar "texto fornecido" nem misturar inglês.

#### 3. Erro de digitação que deveria iniciar revisão virou avaliação sem pendência

Entrada:

```text
qro reivsar precepitação
```

Rota observada:

```text
tutor-revisa / explain / none
```

Resposta gerada:

```text
Avaliação: Sua resposta foi direita...
```

Esse é o pior caso da sessão: o aluno queria revisar, mas o agente avaliou uma
"resposta" que não existia. Em seguida, "me da dica" também virou avaliação sem
pendência. Isso mostra que o classificador ainda não é robusto para typos em
comandos, não só em conceitos.

#### 4. Resposta de revisão foi confundida com nova pergunta

Na segunda sessão, havia revisão pendente de bacias:

```text
Pergunta:
Explique, com suas palavras, o conceito de Bacias Hidrográficas.
```

O aluno respondeu:

```text
bacia hidrográfica é a área que capta água da precipitação e leva o escoamento para um exutório
```

Essa é uma resposta aceitável para a pergunta pendente. Mesmo assim, o agente
roteou como:

```text
tutor-explica / explain / new_request
```

Além de manter a revisão pendente, ele respondeu usando fontes de precipitação e
evapotranspiração, não as fontes principais de bacia. Isso indica que, quando
há revisão pendente, o roteador está deixando termos secundários como
"precipitação" ganharem do contexto da pergunta pendente.

#### 5. Resposta tardia sem pendência criou uma revisão errada

Na terceira sessão, após a falha inicial não havia revisão pendente real. O
aluno escreveu:

```text
a resposta da revisão é: ocorre quando o vapor condensado cai e pode ser convectiva, orográfica e frontal
```

O agente criou uma nova revisão, com tópico interno de bacias, mas pergunta de
precipitação:

```text
Pergunta: O que ocorre durante a precipitação?
```

Esse é um estado inconsistente: tópico e pergunta não batem. Quando o aluno diz
"a resposta da revisão é" sem pendência, o agente deveria explicar que não há
pergunta ativa para avaliar, ou pedir para iniciar uma revisão antes.

#### 6. Pedido fora de escopo durante pendência foi redirecionado silenciosamente

Entrada:

```text
quero revisar teoria musical
```

Havia uma pendência inconsistente. O agente respondeu com pergunta sobre bacia
hidrográfica:

```text
Pergunta: Qual é a definição de bacia hidrográfica?
```

Esse comportamento é perigoso. Se o aluno pede algo fora da base, o agente deve
dizer que não há cobertura suficiente ou perguntar se ele quer continuar a
revisão pendente. Não deve trocar silenciosamente para um tópico coberto.

#### 7. Memória está influenciando, mas também está sendo poluída

A memória apareceu em respostas futuras, especialmente na segunda sessão:

```text
Dado seu nível de compreensão médio em bacias hidrográficas e a revisão pendente...
```

Isso mostra influência real. O problema é que a memória gravou estados ruins:

- `escopo-indefinido` recebeu evidência de um pedido de fontes anteriores;
- `precipitacao` recebeu avaliação de um pedido de dica sem pendência;
- respostas claramente fracas foram marcadas como `medium`;
- houve só uma dúvida frequente registrada, apesar de várias dificuldades.

Hoje a memória é mais um log resumido do que um modelo pedagógico confiável.
Ela precisa de critérios melhores para quando atualizar e como calcular
maestria.

#### 8. Algumas explicações são úteis, mas há desvios de qualidade textual

Exemplos:

- "bola de pinguequinho" soa estranho e infantil demais;
- "Sua resposta foi direita" é erro de português;
- "according to o texto fornecido" mistura idiomas;
- algumas explicações usam exemplos bons, mas às vezes extrapolam ou escolhem
  fontes menos adequadas.

Isso não quebra o sistema, mas afeta confiança e polimento.

#### 9. O pedido de fontes após cancelamento é ambíguo

Depois de cancelar revisão, o aluno perguntou:

```text
Quais fontes você usou na última resposta?
```

A última resposta foi o cancelamento, que não usou fonte. O agente retornou uma
fonte de bacia. Talvez isso seja aceitável como "última resposta com fonte", mas
deveria ser explícito:

```text
A última resposta não usou fontes. Na resposta de conteúdo anterior, usei...
```

### Qualidade da memória observada

Evidência positiva:

- A segunda sessão já começou com `topic_mastery` e `frequent_doubts`.
- A explicação "bem simples" sobre ciclo hidrológico ficou mais didática.
- A recomendação "o que eu deveria estudar agora?" usou a pendência de bacias.

Limites observados:

- A memória não distingue bem erro conceitual, pedido de ajuda, pedido de dica e
  fonte anterior.
- `topic_mastery` é atualizado por interações que não deveriam alterar maestria.
- `medium` aparece mesmo quando a resposta é muito fraca.
- A resposta expõe a categoria de memória de modo pouco natural: "nível de
  compreensão médio".

Conclusão: a memória está entrando no prompt e afetando respostas, mas ainda não
é confiável o bastante para orientar o tutor sem filtros mais fortes.

## Sugestões Para Próxima Sprint

### Prioridade 1: corrigir roteamento com revisão pendente

- Se há `review_state` pendente e a entrada é declarativa, priorizar
  `review_answer` antes de resolver novo tópico.
- Tratar prefixos como `resposta:`, `minha resposta é`, `a resposta da revisão
  é` como resposta somente se houver revisão pendente.
- Se não houver revisão pendente, responder que não há pergunta ativa para
  avaliar e oferecer iniciar uma revisão.
- Em revisão pendente, comparar a entrada com `expected_points` antes de aceitar
  `new_request`.
- Não deixar termos secundários dentro da resposta, como "precipitação", mudarem
  o tópico quando a pendência é de bacias.

### Prioridade 2: robustez de intenção com typos em comandos

- Normalizar/fuzzy match também os verbos de comando, não só os tópicos:
  `reivsar`, `revisr`, `qro`, `qero`, `dika`.
- Adicionar regra: `qro|quero|gostaria + termo parecido com revis*` deve virar
  `start_review`.
- Se o LLM classificar `tutor-revisa/explain/none`, validar se existe título de
  avaliação sem revisão pendente e rejeitar.
- Criar teste longo específico para `qro reivsar precepitação -> start_review`.

### Prioridade 3: melhorar dicas

- Gerar dica a partir de `expected_points`, não da pergunta inteira.
- Criar níveis progressivos de dica por revisão:
  - dica 1: conceito amplo;
  - dica 2: primeiro processo ou palavra-chave;
  - dica 3: estrutura da resposta sem completar a frase.
- Persistir `hint_count` dentro do payload de `review_state` ou derivar por
  mensagens recentes.
- Exemplo desejado:

```text
Dica:
Pense no caminho da água entre atmosfera, superfície e solo. Tente lembrar pelo menos duas etapas antes de falar da chuva.
```

### Prioridade 4: tornar perguntas menos repetitivas

- Gerar perguntas com templates por tipo:
  - definição;
  - comparação;
  - aplicação;
  - completar processo;
  - identificar erro conceitual.
- Salvar `question_type` e evitar repetir o mesmo tipo na mesma sessão.
- Proibir expressões como "texto fornecido" e qualquer mistura de idioma.
- Validar pergunta inicial com um pequeno lint textual antes de salvar
  `review_state`.

### Prioridade 5: limpar política de atualização de memória

- Atualizar `topic_mastery` apenas quando `pending_review_action=answer` e a
  revisão foi realmente avaliada.
- Não atualizar memória em:
  - saudação;
  - escopo;
  - cancelamento;
  - pedido de fontes;
  - pergunta inicial;
  - dica;
  - esclarecimento.
- Calcular `mastery_level` por cobertura de `expected_points`:
  - `low`: 0-40%;
  - `medium`: 40-80%;
  - `high`: 80%+.
- Registrar `frequent_doubts` quando houver `O que faltou`, pedido de explicação
  ou baixa cobertura.
- Nunca gravar `escopo-indefinido` como tópico de domínio pedagógico.

### Prioridade 6: travar evidência pelo tópico pendente

- Quando `pending_review_action=answer`, usar evidências salvas no
  `review_state` como fonte principal.
- Não re-ranquear para outro tópico se a pergunta pendente já tem evidência.
- Se recuperar novas fontes, filtrar pelo tópico da revisão pendente.
- Evitar caso observado em que uma resposta de bacia foi explicada com fontes de
  precipitação/evapotranspiração.

### Prioridade 7: tratamento explícito de fora de escopo

- `quero revisar teoria musical` deve responder fora de escopo, não virar bacia.
- Se há revisão pendente, oferecer duas opções em linguagem natural:
  continuar revisão atual ou cancelar.
- Não substituir tópico pendente por tópico coberto sem confirmação quando o
  termo do aluno não resolve para a base.

### Prioridade 8: polimento textual

- Adicionar validador simples contra:
  - palavras inglesas em resposta portuguesa (`according to`);
  - "texto fornecido";
  - erros recorrentes como "resposta direita";
  - exemplos infantilizados ou estranhos.
- Quando a última resposta não usou fontes, responder isso explicitamente antes
  de listar fontes anteriores de conteúdo.

### Critérios de aceite sugeridos

- Uma sessão com pelo menos 25 turnos deve passar sem:
  - avaliação sem revisão pendente;
  - dica genérica que só repete a pergunta;
  - troca silenciosa para tópico diferente durante pendência;
  - atualização de memória por pedido de fontes/cancelamento/dica;
  - fontes de tópico errado em avaliação de revisão;
  - mistura de idioma na pergunta ou resposta.
- O relatório deve mostrar ao menos uma resposta influenciada pela memória de
  forma natural, sem expor "nível médio" como rótulo interno.
