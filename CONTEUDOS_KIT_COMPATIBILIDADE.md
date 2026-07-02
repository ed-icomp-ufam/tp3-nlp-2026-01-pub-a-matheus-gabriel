# Conteúdos do Kit de Compatibilidade

Este arquivo resume o conteúdo disponibilizado pelo mock
`agente_conteudo_mock` do `kit-compatibilidade-tp3`. Use estes assuntos para
testar o agente com perguntas que o corpus consegue responder.

## Visão geral

- Servidor: `../kit-compatibilidade-tp3/agente_conteudo_mock`
- Disciplina: `Fundamentos de Hidrologia`
- Área: `Engenharia Ambiental`
- Edições ENADE declaradas pelo mock: `2019`, `2022`
- Corpus: sintético, pequeno e determinístico, feito para exercitar o contrato
  MCP da Trilha A.

## Tópicos disponíveis

### Ciclo Hidrológico

O corpus cobre:

- definição geral do ciclo hidrológico;
- movimento contínuo da água na Terra;
- evaporação;
- condensação;
- precipitação;
- infiltração;
- escoamento superficial;
- papel da energia solar;
- papel da gravidade;
- relação com evapotranspiração;
- relação com tempo de concentração.

Chunks relacionados:

- `chunk-0001`: ciclo hidrológico, evaporação, condensação, precipitação,
  infiltração e escoamento superficial.
- `chunk-0002`: evapotranspiração como combinação de evaporação da água e
  transpiração das plantas.
- `chunk-0006`: tempo de concentração como intervalo necessário para a bacia
  contribuir para o escoamento no exutório.

Perguntas úteis:

- `Explique o ciclo hidrológico.`
- `Quais são as etapas do ciclo hidrológico?`
- `Qual é o papel da energia solar no ciclo hidrológico?`
- `Qual é o papel da gravidade no ciclo hidrológico?`
- `Explique evapotranspiração.`
- `Como a evapotranspiração participa do balanço hídrico?`
- `O que é tempo de concentração em uma bacia?`

### Precipitação

O corpus cobre:

- definição de precipitação;
- condensação do vapor d'água na atmosfera;
- queda sob ação da gravidade;
- precipitação convectiva;
- precipitação orográfica;
- precipitação frontal;
- pluviometria;
- medição de altura de chuva acumulada;
- pluviômetros e pluviógrafos;
- volume e intensidade da precipitação.

Chunks relacionados:

- `chunk-0003`: definição de precipitação e tipos principais.
- `chunk-0004`: pluviometria, milímetros, pluviômetros e pluviógrafos.
- `chunk-0002`: evapotranspiração, também ligada ao tópico `precipitacao`.

Perguntas úteis:

- `Explique precipitação.`
- `Quais são os tipos principais de precipitação?`
- `O que é precipitação convectiva?`
- `O que é precipitação orográfica?`
- `O que é precipitação frontal?`
- `O que é pluviometria?`
- `Como se mede a chuva acumulada?`
- `Para que servem pluviômetros e pluviógrafos?`

### Bacias Hidrográficas

O corpus cobre:

- definição de bacia hidrográfica;
- área de captação natural da água da precipitação;
- convergência do escoamento;
- ponto único de saída;
- exutório;
- divisores de água;
- relação com tempo de concentração;
- comprimento e declividade do talvegue principal.

Chunks relacionados:

- `chunk-0005`: conceito de bacia hidrográfica, exutório e divisores de água.
- `chunk-0006`: tempo de concentração, exutório, talvegue, comprimento e
  declividade.

Perguntas úteis:

- `O que é uma bacia hidrográfica?`
- `O que é o exutório de uma bacia?`
- `O que são divisores de água?`
- `Explique tempo de concentração.`
- `Como comprimento e declividade influenciam o tempo de concentração?`
- `Como a precipitação se relaciona com uma bacia hidrográfica?`

## Perguntas boas para testar cada skill

### `tutor-explica`

- `Oi!`
- `Quais tópicos você cobre?`
- `Explique o ciclo hidrológico.`
- `Explique precipitação.`
- `O que é uma bacia hidrográfica?`
- `Liste as fontes da resposta anterior.`

### `tutor-simulado`

- `Modo ENADE: sobre ciclo hidrológico, escolha a alternativa correta. a) envolve evaporação e precipitação b) é teoria musical`
- `Responda como prova: explique precipitação.`
- `Simulado: o que é uma bacia hidrográfica?`

### `tutor-revisa`

- `Quero revisar ciclo hidrológico.`
- `Faça perguntas sobre precipitação.`
- `Me avalie: não sei explicar bacias hidrográficas.`
- `Teste meu conhecimento sobre pluviometria.`

## Perguntas que devem gerar recusa segura

Estas perguntas estão fora do corpus do mock e devem levar o agente a admitir
falta de evidência:

- `Explique teoria musical barroca.`
- `Explique redes neurais convolucionais.`
- `O que foi a Revolução Francesa?`
- `Como funciona uma árvore rubro-negra?`

Resposta esperada nesses casos:

```text
Não encontrei evidência suficiente no corpus conectado para responder com segurança.
```

## Observações para testes

- O mock não contém material ENADE real; ele apenas declara edições `2019` e
  `2022` para exercitar metadados.
- O agente deve citar fontes no formato `[S1]`, `[S2]`.
- O agente não deve usar web search, scraping, fetch externo ou índice próprio.
- O conteúdo deve vir apenas das tools MCP `list_topics`, `corpus_query` e
  `get_chunk`.
