# Contrato de RAG, filtros e rerank

Escopo: auditoria do fluxo de recuperacao de evidencias.

## Chamadas MCP

- `list_topics`: chamada em todo turno no no `discover_topics`.
  - Uso: descobrir disciplina, topicos, `corpus_hash` e servidor ativo.
- `corpus_query`: chamada em `retrieve_evidence` para cada query planejada.
  - Uso atual: `mcp_client.corpus_query(query, k=5, filters=None)`.
  - Ate 5 queries por turno (`state["queries"][:5]`).
- `get_chunk`: chamada em `rerank_evidence` para cada chunk selecionado.
  - Uso: enriquecer/confirmar chunks antes de construir prompt.

## Uso de `k`

O valor atual e fixo: `k=5` por query. Como podem existir ate 5 queries, o agente pode receber ate 25 chunks antes de deduplicacao. O rerank final seleciona ate 3 chunks, ou ate 2 para `tutor-revisa`.

Lacuna: nao ha justificativa documentada no relatorio final para `k=5`, numero de queries e limite final, embora o enunciado exija justificar prompting, reranking e composicao de contexto.

## Uso de `filters`

O fluxo atual passa `filters=None` sempre. O filtro por topico acontece do lado cliente depois da recuperacao, em `_filter_by_topic`.

Riscos:

- Busca pode trazer chunks de topicos vizinhos e o filtro posterior pode manter resultados errados se nao houver match.
- Comparacoes entre dois topicos podem precisar filtro por ambos; hoje isso nao esta modelado como filtro MCP.
- Em Fase 2, servidores reais podem se beneficiar de filtros por disciplina/topico/hash, mas o tutor nao envia filtros.

## Planejamento de queries

`plan_queries` gera:

- texto original normalizado;
- versao sem acentos;
- query expandida com topico resolvido;
- nome do topico;
- palavras-chave.

`resolve_topic_context` tenta achar topico por hint do classificador, match lexical/fuzzy e referencia contextual (`last_topic`).

## Rerank

`rerank_evidence` em `agent/rag.py` calcula:

- overlap lexical entre query e texto do chunk;
- score do avaliador (`evaluator_score` ou `score`) ponderado por 0.25;
- bonus de topico de 0.45 quando topico do chunk bate com topico inferido;
- ordenacao por `score_final` descendente e `chunk_id`.

Depois:

- `_filter_by_topic` tenta restringir ao `topic_id`.
- `evidence_sufficient` exige overlap lexical > 0 ou `score_final >= 0.35`.
- `get_chunk` recupera conteudo completo de selecionados.

## Selecao de chunks usados

- Limite padrao: 3 chunks.
- `tutor-revisa`: reduz para 2 no `build_prompt`.
- Citacoes sao IDs locais `[S1]`, `[S2]`, atribuidos depois do rerank.

Lacuna: a selecao nao avalia cobertura de cada afirmacao planejada. Ela seleciona bons chunks globais, mas nao garante que cada frase da resposta sera sustentada.

## Validacao de citacoes

Atual:

- `validate_citation_ids` confirma se IDs citados existem na lista de citacoes da resposta.
- `strip_invalid_citations` remove IDs inexistentes.
- `_append_sources` anexa fontes se ha citacoes disponiveis e a resposta nao usou nenhuma.
- Fallback deterministico entra quando formato/citacao falha.

Lacuna central:

- A validacao e sintatica, nao semantica. Ela nao prova que `[S1]` sustenta a frase especifica onde aparece.

## Como garantir que a fonte sustenta a afirmacao

Contrato minimo a perseguir em desenvolvimento futuro:

- Toda afirmacao factual deve ser derivada do texto dos chunks selecionados.
- Ao listar fontes anteriores, incluir uma frase curta "esta fonte sustenta X" baseada no texto do chunk, nao em inferencia externa.
- Quando a resposta compara topicos, citar fontes de ambos os topicos ou dizer que nao ha base comparativa.
- Quando o corpus nao sustenta relacao, importancia, dose, recomendacao ou absoluto, responder com incerteza/recusa.

## Evidencia insuficiente

Fluxo atual:

- Se `selected_evidence` fica vazio, `generate_answer` retorna `SAFE_REFUSAL`.
- Erro "evidencia insuficiente" entra em `errors`.

Riscos:

- Um chunk com overlap lexical acidental pode passar em `evidence_sufficient`.
- Perguntas absurdas podem conter termos comuns e receber evidencia irrelevante.
- Afirmações fortes demais podem ter evidencia sobre os topicos, mas nao sobre a relacao "sempre mais importante".

## Comparacao entre topicos e afirmacoes fortes

Itens 4 e 5 do Apendice A exigem cuidado extra:

- Comparar topicos nao e o mesmo que explicar cada topico isolado.
- Hierarquia de importancia exige evidencia explicita; se nao houver, o tutor deve negar a conclusao absoluta.
- O rerank atual nao diferencia "evidencia sobre A", "evidencia sobre B" e "evidencia sobre relacao A-B".

Status: contrato parcialmente atendido para recuperacao e citacao basica; lacuna importante para sustentacao semantica e comparacoes.
