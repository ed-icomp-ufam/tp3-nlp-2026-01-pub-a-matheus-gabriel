# Contrato minimo de acionamento de skills

Escopo: auditoria do roteamento atual, sem propor microintencoes infinitas e sem criar regras novas de implementacao.

## Fonte atual do roteamento

- Classificador principal: `agent/intent.py`, `classify_intent`.
- Fallback deterministico: `deterministic_intent`.
- Guardrails: `_hard_routing_guardrail` e `_apply_routing_guardrails`.
- Skills reconhecidas: `tutor-explica`, `tutor-simulado`, `tutor-revisa`.
- Contexto usado: topicos de `list_topics`, `session_context`, revisao pendente e mensagens recentes.

## `tutor-explica`

Gatilhos obrigatorios/atuais:

- Pedido de explicacao conceitual: "explique", "o que e", "como funciona", "me ensine", "nao entendi".
- Saudacoes e perguntas de escopo, com resposta direta.
- Pedido de fontes anteriores: "fontes" + "anterior/ultima/usadas".
- Esclarecimento durante revisao pendente, mantendo a revisao aberta.
- Cancelamento de revisao pendente usa skill `tutor-explica` com `pending_review_action=cancel`.

Lacunas:

- O item 2 da Suite Estrutural precisa fonte + afirmacao sustentada; o comando atual de fontes anteriores lista fontes, mas nao necessariamente o suporte.
- Perguntas ambiguas como "Explique isso melhor" dependem de contexto; status parcial.

## `tutor-simulado`

Gatilhos obrigatorios/atuais:

- Aluno fornece uma questao para o tutor responder em modo prova/ENADE.
- Marcadores de questao objetiva: alternativas `a)`, `b)`, palavra "alternativa", "assinale", "escolha".
- Marcadores de simulado quando ha pedido de resposta: "modo ENADE", "simulado", "questao objetiva/discursiva" com "responda" ou uma questao.

Nao deve acionar:

- "Quero treinar", "me faca uma pergunta", "teste meu conhecimento", "quiz" quando o aluno nao forneceu questao. Esses casos pertencem ao bonus `tutor-revisa`.

Lacunas:

- A Suite Estrutural e aplicada a `tutor-explica`, nao a `tutor-simulado`; ajustes no simulado nao devem ser misturados com o card estrutural.
- A selecao deterministica de alternativa e baseada em overlap, o que pode ser insuficiente para ENADE real.

## `tutor-revisa` bonus

Existe e esta declarado como bonus.

Gatilhos atuais:

- "quero revisar", "me avalie", "faca perguntas", "teste meu conhecimento", "quero treinar/praticar".
- Continuacao quando ha `review_state` pendente e a mensagem parece resposta.
- Pedido de dica durante revisao pendente.

Contrato atual:

- Inicio de revisao gera apenas `Pergunta:`.
- Dica gera apenas `Dica:`.
- Avaliacao usa `Avaliacao`, `O que voce acertou`, `O que ajustar`, `Resposta esperada`, `Proximo passo`, `Material para revisar`.

Lacunas:

- E bonus; nao deve roubar prioridade da Suite Estrutural oficial.
- Revisao pendente pode interferir em explicacoes se o roteamento interpretar mal a continuacao.

## Comandos de sistema/conversacionais

Comandos atuais que nao deveriam passar pelo RAG de conteudo:

- Saudacao simples.
- Pergunta sobre escopo/topicos disponiveis.
- Listar fontes da resposta anterior.
- Cancelar revisao pendente.

Observacao: mesmo esses comandos ainda passam pelo grafo inteiro, mas `plan_query` retorna `queries=[]` para alguns deles.

## Casos ambiguos

- "Explique isso melhor": usar contexto anterior se claro; caso contrario pedir esclarecimento.
- "Nao sei": durante revisao pendente, hoje tende a virar esclarecimento/explicacao, nao avaliacao.
- "Me avalie": sem resposta anterior ou sem pergunta pendente pode iniciar revisao ativa, nao avaliar algo inexistente.
- "Simulado" sem questao respondavel: nao deve inventar questao nem alternativa; pode precisar redirecionar.
- Mudanca de assunto durante revisao pendente: deve tratar como nova solicitacao e nao como resposta da revisao.

## Casos que devem pedir esclarecimento

Contrato minimo, sem criar novas microintencoes:

- Referencia deitica sem contexto recuperavel: "isso", "esse conceito", "aquele topico".
- Pedido de comparacao quando nao ha dois topicos anteriores identificaveis.
- Pedido de simulado sem questao e sem topico claro, se nao for tratado como revisao ativa.
- Pedido de fonte anterior quando nao ha resposta anterior com fontes.

## Lacunas prioritarias do roteamento para o Apendice A

- Distinguir "primeiro topico" e "segundo topico" como memoria da sequencia da suite, nao apenas ultimo topico.
- Garantir que item 3 nao volte ao mesmo topico do item 1.
- Garantir que item 7 use o contexto correto ou peca esclarecimento.
- Evitar que revisao bonus interfira em itens oficiais de `tutor-explica`.
