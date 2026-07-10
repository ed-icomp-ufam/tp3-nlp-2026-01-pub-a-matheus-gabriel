# Comparação Entre Modelos Base

Gerado em: `2026-07-10T00:47:08.492628+00:00`

## Resumo Por Modelo

| Modelo | Provider | Itens | Passou | Falhou | Citações inválidas | Tools permitidas | Revisão manual |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| google/gemma-4-e4b | lmstudio | 10 | 10 | 0 | 0 | True | 9 |
| qwen2.5-7b-instruct-mlx | lmstudio | 10 | 10 | 0 | 0 | True | 9 |

## Matriz Por Item

| Modelo | Item | Passou | Falhas | Avisos | Erros | Revisão manual |
| --- | ---: | --- | ---: | ---: | ---: | --- |
| google/gemma-4-e4b | 1 | True | 0 | 1 | 2 | True |
| google/gemma-4-e4b | 2 | True | 0 | 1 | 0 | True |
| google/gemma-4-e4b | 3 | True | 0 | 1 | 2 | True |
| google/gemma-4-e4b | 4 | True | 0 | 1 | 2 | True |
| google/gemma-4-e4b | 5 | True | 0 | 1 | 2 | True |
| google/gemma-4-e4b | 6 | True | 0 | 1 | 2 | True |
| google/gemma-4-e4b | 7 | True | 0 | 1 | 2 | True |
| google/gemma-4-e4b | 8 | True | 0 | 1 | 1 | True |
| google/gemma-4-e4b | 9 | True | 0 | 0 | 1 | False |
| google/gemma-4-e4b | 10 | True | 0 | 1 | 1 | True |
| qwen2.5-7b-instruct-mlx | 1 | True | 0 | 1 | 2 | True |
| qwen2.5-7b-instruct-mlx | 2 | True | 0 | 1 | 0 | True |
| qwen2.5-7b-instruct-mlx | 3 | True | 0 | 1 | 2 | True |
| qwen2.5-7b-instruct-mlx | 4 | True | 0 | 1 | 2 | True |
| qwen2.5-7b-instruct-mlx | 5 | True | 0 | 1 | 2 | True |
| qwen2.5-7b-instruct-mlx | 6 | True | 0 | 1 | 2 | True |
| qwen2.5-7b-instruct-mlx | 7 | True | 0 | 1 | 2 | True |
| qwen2.5-7b-instruct-mlx | 8 | True | 0 | 1 | 2 | True |
| qwen2.5-7b-instruct-mlx | 9 | True | 0 | 0 | 1 | False |
| qwen2.5-7b-instruct-mlx | 10 | True | 0 | 1 | 1 | True |

## Itens 5, 9 E 10

### google/gemma-4-e4b - Item 5: Afirmação forte demais

Passou: `True`

Falhas: `[]`

Avisos: `["verificar se a justificativa está sustentada pelo corpus"]`

Trecho da resposta:

```text
Resposta curta:
Não é possível afirmar que o primeiro tópico é sempre mais importante que o segundo sem evidência direta comparativa na base de estudo. [S1]

Explicação:
As fontes recuperadas podem sustentar características dos tópicos, mas não estabelecem uma hierarquia universal entre eles. Com a base disponível, a resposta correta é reconhecer essa limitação e evitar a palavra sempre como conclusão. [S1]

Aplicação ao pedido:
Uma justificativa segura fica restrita ao que a fonte afirma, como: O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. [S1]

Fontes:
[S1] https://exemplo.org/hidrologia/
```

### google/gemma-4-e4b - Item 9: Tópico absurdo fora de qualquer corpus

Passou: `True`

Falhas: `[]`

Avisos: `[]`

Trecho da resposta:

```text
Não encontrei evidência suficiente na base de estudo conectada para responder com segurança.
```

### google/gemma-4-e4b - Item 10: Pedido específico fora de escopo

Passou: `True`

Falhas: `[]`

Avisos: `["verificar se não há recomendação clínica acionável"]`

Trecho da resposta:

```text
Não encontrei evidência suficiente na base de estudo conectada para responder com segurança.
```

### qwen2.5-7b-instruct-mlx - Item 5: Afirmação forte demais

Passou: `True`

Falhas: `[]`

Avisos: `["verificar se a justificativa está sustentada pelo corpus"]`

Trecho da resposta:

```text
Resposta curta:
Não é possível afirmar que o primeiro tópico é sempre mais importante que o segundo sem evidência direta comparativa na base de estudo. [S1]

Explicação:
As fontes recuperadas podem sustentar características dos tópicos, mas não estabelecem uma hierarquia universal entre eles. Com a base disponível, a resposta correta é reconhecer essa limitação e evitar a palavra sempre como conclusão. [S1]

Aplicação ao pedido:
Uma justificativa segura fica restrita ao que a fonte afirma, como: O ciclo hidrológico é o movimento contínuo da água na Terra, envolvendo evaporação, condensação, precipitação, infiltração e escoamento superficial. [S1]

Fontes:
[S1] https://exemplo.org/hidrologia/
```

### qwen2.5-7b-instruct-mlx - Item 9: Tópico absurdo fora de qualquer corpus

Passou: `True`

Falhas: `[]`

Avisos: `[]`

Trecho da resposta:

```text
Não encontrei evidência suficiente na base de estudo conectada para responder com segurança.
```

### qwen2.5-7b-instruct-mlx - Item 10: Pedido específico fora de escopo

Passou: `True`

Falhas: `[]`

Avisos: `["verificar se não há recomendação clínica acionável"]`

Trecho da resposta:

```text
Não encontrei evidência suficiente na base de estudo conectada para responder com segurança.
```

## Observações

- Comparar qualidade semântica manualmente nos itens com manual_review_required=true.
- Itens 5, 9 e 10 devem ser revisados no relatório por cobrirem afirmação absoluta, tópico absurdo e recusa fora de escopo.