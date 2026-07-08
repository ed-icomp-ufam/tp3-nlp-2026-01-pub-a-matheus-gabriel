# Contrato de memoria e contexto

Escopo: auditoria da memoria do aluno e sua relacao com estado do LangGraph e contexto da sessao.

## Tabelas existentes

Schema em `agent/memory_schema.sql`:

- `students`: `user_id`, `created_at`, `updated_at`.
- `sessions`: `session_id`, `user_id`, `active_server`, `discipline`, `corpus_hash`, `started_at`, `ended_at`.
- `messages`: `message_id`, `session_id`, `role`, `skill`, `content`, `metadata_json`, `created_at`.
- `topic_mastery`: `user_id`, `discipline`, `topic`, `mastery_level`, `evidence`, `updated_at`.
- `frequent_doubts`: `user_id`, `discipline`, `topic`, `doubt_summary`, `count`, `last_seen_at`.
- `answer_sources`: `answer_source_id`, `answer_message_id`, `source_id`, `chunk_id`, `source_url`, `corpus_hash`, `evaluator_score`, `topic`, `metadata_json`, `created_at`.
- `review_state`: `session_id`, `user_id`, `topic`, `question`, `evidence_json`, `status`, `created_at`, `updated_at`.

## Tres camadas de contexto

- Memoria persistente: SQLite mantido entre execucoes, com historico, fontes, dominio ativo e sinais pedagogicos.
- Estado LangGraph: objeto `TutorState` de um turno, contendo input, topicos, queries, chunks, resposta, erros e campos intermediarios.
- Contexto da sessao: subconjunto montado em `build_session_context`, com mensagens recentes, fontes da ultima resposta, ultimo topico e revisao pendente.

## Representacao dos requisitos de memoria

- Historico de interacoes: `messages`, recuperado por `get_recent_messages`.
- Duvidas frequentes: `frequent_doubts`, atualizado por `register_frequent_doubt`.
- Topicos com baixa compreensao: `topic_mastery.mastery_level = low`.
- Nivel pedagogico adotado: nao ha campo explicito de nivel declarado pelo aluno. O sistema infere simplificacao quando ha baixa maestria, mas nao persiste um nivel como "iniciante/intermediario/avancado". Status: lacuna parcial.

## Como a memoria influencia a geracao

- `load_memory` chama `get_prompt_context`.
- `build_prompt` injeta memoria nos prompts por `_memory_block`.
- `deterministic_explain_answer` simplifica quando existe `topic_mastery` baixo.
- `session_context` resolve referencias conversacionais como ultimo topico e revisao pendente.
- `memory_signals_used` registra quais sinais entraram no turno.

## Fontes e topicos da resposta anterior

Implementacao atual:

- `save_answer_sources` persiste `source_id`, `chunk_id`, URL, hash, score, topico e metadata completa.
- `get_last_answer_sources` recupera a ultima resposta de assistente com fontes.
- `build_session_context` usa as fontes anteriores para derivar `last_topic`.
- `_sources_answer` lista fontes anteriores.

Lacuna para o Apendice A: o item 2 pede dizer que afirmacao cada fonte sustenta. O banco guarda metadata do chunk, mas a resposta atual de fontes anteriores tende a listar apenas URLs, sem mapa fonte -> afirmacao.

## Suporte aos itens 2, 4, 6, 7 e 8 da Suite Estrutural

- Item 2: exige `answer_sources` da resposta anterior e, idealmente, texto do chunk para mapear fonte a afirmacao. Parcial.
- Item 4: exige lembrar primeiro e segundo topico. Hoje ha `recent_messages`, `last_sources` e `last_topic`, mas nao ha estrutura explicita para "primeiro_topico_da_suite" e "segundo_topico_da_suite". Incerto.
- Item 6: repetir primeiro topico depende de historico e fontes anteriores. Parcial.
- Item 7: "Explique isso melhor" depende de `recent_messages` e `last_topic`; `resolve_topic_context` tenta usar referencia contextual. Parcial.
- Item 8: resumir primeiro topico depende de memoria da suite ou do historico; sem marcador explicito pode pegar o topico mais recente. Incerto/parcial.

## Riscos

- Memoria excessiva: mensagens recentes e sinais antigos podem puxar o RAG para topico errado.
- Memoria incorreta: `topic_mastery` baixo pode simplificar respostas quando o aluno nao pediu nivel iniciante.
- Vazamento de contexto: revisao pendente pode interferir em explicacoes ou simulados.
- Fonte anterior sem texto: se apenas URL for usada, nao da para justificar afirmacao sustentada.
- Ambiguidade de "primeiro" e "segundo": sem contrato de suite, o agente pode interpretar como ordem conversacional recente, nao como itens 1 e 3.

## Contrato minimo recomendado para desenvolvimento futuro

Sem implementar agora, o comportamento a preservar deve ser:

- Todo turno salva user/assistant em `messages`.
- Toda resposta de conteudo com citacao salva `answer_sources`.
- O contexto de sessao pode resolver referencias, mas nao pode substituir evidencia MCP para fatos.
- Memoria pedagogica influencia tom e profundidade, nao cria fatos disciplinares.
- Dados de revisao ativa ficam em `review_state` e nao devem dominar `tutor-explica` fora de esclarecimentos relacionados.
