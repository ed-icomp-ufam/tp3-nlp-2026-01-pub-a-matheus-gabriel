# Estado do Sistema — Sprint Memória e Intenção

Data: 2026-07-03

## Fluxo LangGraph

O turno passa por:

1. inicialização do turno;
2. `list_topics`;
3. carregamento de memória SQLite;
4. derivação de `session_context`;
5. classificação de intenção;
6. resolução de tópico e queries expandidas;
7. recuperação/reranking MCP;
8. montagem de prompt;
9. geração/validação;
10. atualização de memória e logs.

O roteamento não depende mais apenas de gatilhos literais. A revisão pendente
entra como contexto, mas não força automaticamente `tutor-revisa`.

## Memória SQLite

A memória continua salvando `students`, `sessions`, `messages`,
`topic_mastery`, `frequent_doubts` e `answer_sources`.

Foi adicionada `review_state`, com uma revisão ativa por sessão:

- `session_id`;
- `user_id`;
- `topic`;
- `question`;
- `evidence_json`;
- `status`: `pending`, `completed` ou `cancelled`;
- timestamps de criação/atualização.

Quando o tutor gera uma pergunta de revisão, salva `review_state=pending`.
Quando o aluno responde à pergunta pendente, a revisão é avaliada e marcada como
`completed`. Se o aluno pede esclarecimento, a revisão permanece `pending`.

## Classificação de Intenção

`agent/intent.py` tenta usar o mesmo LLM configurado para o tutor quando
`TUTOR_USE_INTENT_LLM` permite. Se o LLM falhar, estiver desligado ou retornar
JSON inválido, o fallback determinístico assume.

Saída do classificador:

- `skill`;
- `intent`;
- `topic_hint`;
- `normalized_query`;
- `confidence`;
- `pending_review_action`;
- `intent_source`.

`pending_review_action` pode ser:

- `answer`: avaliar resposta e concluir revisão;
- `clarification`: explicar dúvida e manter revisão aberta;
- `new_request`: atender nova solicitação e manter revisão aberta;
- `cancel`: cancelar revisão;
- `none`: sem revisão ativa no turno.

## Query Expansion

`agent/rag.py` normaliza acentos, usa fuzzy matching via `difflib` contra
tópicos retornados por `list_topics` e monta queries com:

- entrada original;
- entrada normalizada;
- tópico canônico resolvido;
- contexto da sessão quando a pergunta é vaga.
- expansão conceitual geral para linguagem como "rodando", "circular" e
  "volta", adicionando o termo "ciclo" à consulta.

Não há aliases fixos de Hidrologia no código.

## Formato de Resposta

`tutor-explica` usa:

```text
Resposta curta:
Explicação:
Exemplo:
Fontes:
```

`Limite da resposta:` não é mais seção obrigatória. Limitação ou incerteza só
aparece quando as evidências forem parciais ou insuficientes.

## Evidência de Teste

Smokes adicionados:

- `evaluation/structural/typo_query_smoke.py`;
- `evaluation/structural/session_context_smoke.py`;
- `evaluation/structural/review_state_smoke.py`;
- `evaluation/structural/intent_classifier_smoke.py`;
- `evaluation/mock_interaction/testes_md_interaction_suite.py`.
