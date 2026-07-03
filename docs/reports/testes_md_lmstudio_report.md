# Testes de Interação com Agente LLM

Origem dos casos: `/Users/matheus/Documents/Obsidian Vault/NLP_TP3/Testes.md`
Suíte executada: `evaluation/mock_interaction/testes_md_interaction_suite.py`
Modelo configurado: LM Studio via endpoint OpenAI-compatible
Resultado geral: passou, 6/6 casos.

## Resumo

| Caso | Skill | Intenção | Ação de revisão | Chunks usados | Resultado |
| --- | --- | --- | --- | --- | --- |
| O que é baxia hidrográfica? | `tutor-explica` | `explain` | `none` | `chunk-0005`, `chunk-0006` | passou |
| O que é precepitação? | `tutor-explica` | `explain` | `none` | `chunk-0003`, `chunk-0004` | passou |
| A água fica rodando como? | `tutor-explica` | `explain` | `none` | `chunk-0001`, `chunk-0002` | passou |
| Como funciona esse negócio da chuva? | `tutor-explica` | `explain` | `none` | `chunk-0001`, `chunk-0002` | passou |
| quero revisar bacia hidrográfica | `tutor-revisa` | `start_review` | `none` | `chunk-0005`, `chunk-0006` | passou |
| gostaria de revisar o conceito de preciptação | `tutor-revisa` | `start_review` | `new_request` | `chunk-0003`, `chunk-0004` | passou |

## Caso 1 — Typo em Bacia Hidrográfica

Entrada:

```text
O que é baxia hidrográfica?
```

Tópico resolvido:

```text
bacias-hidrograficas / Bacias Hidrográficas
```

Queries geradas:

```text
o que é bacia hidrográfica?
o que e bacia hidrografica?
o que e bacia hidrografica? Bacias Hidrográficas
Bacias Hidrográficas
bacia hidrografica
```

Resposta:

```text
Resposta curta:
Bacia hidrográfica é a área que direciona a água das chuvas para um único ponto de saída.

Explicação:
Uma bacia hidrográfica, também conhecida como bacia ou bacia fluvial, é uma área geográfica onde todas as águas da precipitação convergem para um único ponto de saída, geralmente uma corrente d'água principal. Esta área é delimitada pelos divisores de água, que são as linhas imaginárias onde a água flui em direções opostas.

Exemplo:
Imagine uma montanha com várias rios menores que se juntam para formar um rio maior. A área coberta por esta montanha, incluindo todas as pequenas rios e a grande corrente principal, constitui uma bacia hidrográfica.

Fontes:
[S1] https://exemplo.org/hidrologia/bacia-conceito
```

## Caso 2 — Typo em Precipitação

Entrada:

```text
O que é precepitação?
```

Tópico resolvido:

```text
precipitacao / Precipitação
```

Queries geradas:

```text
o que é precipitação?
o que e precipitacao?
o que e precipitacao? Precipitação
Precipitação
o que é precipitação? Precipitação
```

Resposta:

```text
Resposta curta:
Precepitação é o processo pelo qual o vapor d'água na atmosfera condensa-se e cai como chuva, neve ou outras formas de precipitação.

Explicação:
A precipitação ocorre quando o vapor d'água na atmosfera condensa-se e atinge tamanho suficiente para cair sob ação da gravidade. Existem vários tipos principais de precipitação, incluindo precipitação convectiva (geralmente associada a tempestades), orográfica (ocorrendo quando o ar úmido é forçado a subir e resfriar ao passar por montanhas) e frontal (ocorrendo quando diferentes massas de ar se encontram).

Fontes:
[S1]
```

## Caso 3 — Linguagem Vaga sobre o Ciclo Hidrológico

Entrada:

```text
A água fica rodando como?
```

Tópico resolvido:

```text
ciclo-hidrologico / Ciclo Hidrológico
```

Queries geradas:

```text
como a agua fica rodando?
como a agua fica rodando? ciclo Ciclo Hidrológico
Ciclo Hidrológico
agua fica rodando
```

Resposta:

```text
Resposta curta:
A água não "roda" fisicamente, mas sim circula através do ciclo hidrológico.

Explicação:
No ciclo hidrológico, a água viaja por diferentes caminhos: é evaporada do solo e corpos d'água, condensa-se formando nuvens, precipita-se em forma de chuva ou neve, infiltra-se no solo ou escoa sobre ele, e eventualmente retorna aos corpos d'água. Este movimento contínuo é o que pode parecer como "rotação" da água.

Exemplo:
Imagine uma gota de chuva que cai em um lago. Ela será absorvida pelo solo, parte dela retornará à atmosfera através da evapotranspiração e outra parte irá para rios, escoando até o mar. Daí, a água será filtrada e evaporada novamente, iniciando todo o ciclo de novo.

Fontes:
[S1] [S2]
```

## Caso 4 — Linguagem Informal sobre Chuva

Entrada:

```text
Como funciona esse negócio da chuva?
```

Tópico resolvido:

```text
ciclo-hidrologico / Ciclo Hidrológico
```

Queries geradas:

```text
como funciona a chuva
como funciona a chuva Ciclo Hidrológico
Ciclo Hidrológico
chuva funciona
```

Resposta:

```text
Resposta curta:
A chuva é parte da precipitação no ciclo hidrológico, onde água evaporada do solo e corpos d'água condensa-se na atmosfera e cai como chuva.

Explicação:
No ciclo hidrológico, a água evapora do solo e corpos d'água, como oceanos e rios. Essa água vaporizada se eleva na atmosfera e, com a queda da temperatura, condensa-se formando nuvens. Quando o volume de água na nuvem é suficiente, ela cai como chuva, neve ou outras formas de precipitação.

Exemplo:
Imagine uma lagoa evaporando água para o ar. Essa água vaporizada se eleva e, ao encontrar uma massa de ar frio, condensa-se formando nuvens. Se o volume de água na nuvem for grande o suficiente, ela cai como chuva.

Fontes:
[S1] O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. A energia solar e a gravidade são os principais agentes que mantêm o ciclo em funcionamento. [S1]
[S2] A evapotranspiração combina a evaporação da água do solo e dos corpos hídricos com a transpiração das plantas. É uma componente central do balanço hídrico de uma bacia. [S2]
```

## Caso 5 — Acionamento de Revisão

Entrada:

```text
quero revisar bacia hidrográfica
```

Tópico resolvido:

```text
bacias-hidrograficas / Bacias Hidrográficas
```

Queries geradas:

```text
revisar bacia hidrográfica
revisar bacia hidrografica
revisar bacia hidrografica Bacias Hidrográficas
Bacias Hidrográficas
bacia hidrografica revisar
```

Resposta:

```text
Pergunta:
O que é uma bacia hidrográfica e como ela se relaciona com o ciclo hidrológico?

Avaliação:
Ainda não avaliei uma resposta sua; responda à pergunta para eu apontar acertos e lacunas.

Lacunas percebidas:
1. Definição detalhada de bacia hidrográfica.
2. Relação entre a bacia hidrográfica e o ciclo hidrológico.
3. Conceito de tempo de concentração (embora esteja relacionado, não foi diretamente mencionado na pergunta do aluno).

Recomendação de revisição:
Peça ao aluno que defina uma bacia hidrográfica e explique como ela se integra no ciclo hidrológico. Inclua a discussão sobre o tempo de concentração, que é um conceito importante relacionado à bacia hidrográfica.

Fontes:
[S1] https://exemplo.org/hidrologia/bacia-conceito
[S2] https://exemplo.org/hidrologia/tempo-concentracao
[S3] https://exemplo.org/hidrologia/evapotranspiracao
```

Observação: houve normalização de formato pelo agente nesta resposta.

## Caso 6 — Nova Revisão com Revisão Pendente

Entrada:

```text
gostaria de revisar o conceito de preciptação
```

Tópico resolvido:

```text
precipitacao / Precipitação
```

Ação de revisão:

```text
new_request
```

Queries geradas:

```text
gostaria de revisar o conceito de preciptacao
gostaria de revisar o conceito de preciptacao Precipitação
Precipitação
conceito gostaria preciptacao revisar
```

Resposta:

```text
Pergunta: O que é precipitação e quais são os principais tipos dela?

Avaliação: A resposta do aluno não forneceu uma definição clara da precipitação nem mencionou os principais tipos. A resposta curta sobre a chuva, que é uma parte da precipitação, foi fornecida em um contexto anterior.

Lacunas percebidas:
1. Definição completa da precipitação.
2. Menção aos principais tipos de precipitação (convectiva, orográfica e frontal).
3. Relação entre a precipitação e o ciclo hidrológico.

Recomendação de revisão: O aluno deve fornecer uma definição completa da precipitação, incluindo os principais tipos mencionados em [S1], e explicar como a precipitação se relaciona com o ciclo hidrológico.

Fontes:
[S1] https://exemplo.org/hidrologia/precipitacao-tipos
[S2] https://exemplo.org/hidrologia/pluviometria
[S3] https://exemplo.org/hidrologia/evapotranspiracao
```

## Observações

- A seção fixa `Limite da resposta:` não apareceu em nenhum caso.
- O classificador conseguiu acionar `tutor-revisa` nos pedidos de revisão.
- A query expansion corrigiu ou compensou erros como `baxia`, `precepitação` e `preciptação`.
- A linguagem vaga sobre a água "rodando" foi resolvida como `ciclo-hidrologico`.
