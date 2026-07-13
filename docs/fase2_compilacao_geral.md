# Compilação da Fase 2

## Escopo

A Fase 2 conectou o tutor A-G2, de Gabriel Rafael e Matheus Henrique, aos dois
servidores obrigatórios e a um terceiro servidor usado como bônus:

| Grupo | Integrantes | Disciplina |
| --- | --- | --- |
| B-P7 | Gladson Souza de Araújo | Contabilidade I |
| B-P8 | Jacó Miranda dos Santos | Cálculo I |
| B-G1, bônus | Nathã Barbosa de Souza Pinto e Cristiano Cardoso Cavalcante Lima | Cálculo II |

O cliente permaneceu inalterado. Cada integração modificou somente a
configuração externa do processo MCP. Em todas as execuções, a allowlist ficou
restrita a `list_topics`, `corpus_query` e `get_chunk`.

## Procedimento

Cada servidor passou por três etapas:

1. smoke test de descoberta, consulta, recuperação por `chunk_id` e metadados;
2. Suíte Estrutural de dez itens na mesma sessão com `tutor-explica`;
3. Suíte de Conteúdo ENADE com `tutor-simulado`.

B-P7 e B-P8 foram avaliados com 20 questões objetivas. A curadoria do B-G1
continha 19 objetivas e a discursiva D4. As métricas objetivas comparam a
alternativa extraída ao gabarito oficial. A discursiva usa BERTScore e uma
rubrica de utilidade, coerência, fidelidade e adequação ao tom. A auditoria de
citações separa presença de fonte, correção da citação, sustentação da resposta
e alucinação.

As execuções usaram `qwen2.5-7b-instruct-mlx`, temperatura zero e configuração
determinística. O `corpus_hash` identifica o recorte de cada base:

| Grupo | Corpus hash |
| --- | --- |
| B-P7 | `3fb5657c4ed1f57036224553f6dea0770f6fddaf28d5bcb41b888e0802172ff6` |
| B-P8 | `c8b7a2d7ab81e70f36575a1977f2a9ac935be4335ea7dfe05488c927c88fe165` |
| B-G1 | `6c909c2b29bfe55fc5ad5bf1870b9002e682e2dce02439209f49ff6404c30d65` |

## Resultados consolidados

| Grupo | Smoke | Estrutural | ENADE | Citações corretas |
| --- | ---: | ---: | ---: | ---: |
| B-P7 | aprovado | 7/10, manual | 8/20 (40%) | 0/20 |
| B-P8 | aprovado | 8/10, manual | 9/20 (45%) | 0/20 |
| B-G1, bônus | aprovado | 9/10, automática | 0/19 objetivas; D4 F1 0,499881 | 0/20 |

Todos os itens foram executados sem erro de transporte. As diferenças surgiram
na continuidade conversacional, na cobertura temática e na relação entre os
chunks recuperados e a resposta, não na comunicação MCP.

### B-P7 — Contabilidade I

O smoke test confirmou as três tools e o round-trip do chunk. Na Suíte
Estrutural, sete itens passaram na avaliação manual. Na avaliação ENADE, o tutor
obteve oito acertos, onze erros e uma resposta sem alternativa detectável. As
20 respostas continham citação, mas os trechos recuperados não sustentaram
integralmente nenhuma resposta segundo a auditoria aplicada.

### B-P8 — Cálculo I

O servidor expôs as três tools obrigatórias e uma extensão própria,
`solve_integral`. O tutor descobriu a extensão, mas não a chamou. O resultado
estrutural foi 8/10. Na suíte ENADE, foram nove acertos e onze erros. A avaliação
linha a linha confirmou citação presente em 20/20 respostas, sem citação correta
ou resposta integralmente sustentada.

### B-G1 — Cálculo II

A terceira integração descobriu sete tópicos e completou 62 chamadas permitidas,
sem erro. A Suíte Estrutural passou em 9/10 heurísticas; o item 7 perdeu o tópico
em uma referência ambígua. O item 10 recusou corretamente uma orientação médica,
embora a auditoria separada tenha sinalizado fontes acadêmicas irrelevantes na
recusa.

Na Suíte de Conteúdo, as 19 objetivas foram respondidas como `indeterminada`,
com acurácia 0/19. A D4 foi tratada como questão objetiva e não resolveu os dois
itens solicitados. O BERTScore foi `P=0,513701`, `R=0,486785` e `F1=0,499881`.
As duas passagens da rubrica produziram médias de 1,0 em utilidade, 1,5 em
coerência, 1,0 em fidelidade e 1,0 em tom. As 20 respostas tinham citações, mas
nenhuma sustentava adequadamente a resposta específica. Como o tutor não
apresentou soluções matemáticas factuais, a auditoria não registrou alucinação
factual nessa integração.

## Casos representativos

| Caso | Observação | Implicação |
| --- | --- | --- |
| B-P7, estrutural 4 | o referente do primeiro turno não foi ancorado ao tópico descoberto | preservar o identificador do tópico no estado da sessão |
| B-P7, Q18 | a alternativa coincidiu com o gabarito, mas a fonte não sustentava fluxo de caixa descontado | separar confiança da alternativa e suficiência da evidência |
| B-P8, estrutural 7 | a palavra “funções” deslocou a conversa para conteúdo pedagógico | aumentar o peso do tópico ativo no reranqueamento |
| B-P8, Q28 | uma questão pedagógica ficou fora da cobertura de Cálculo I | recusar quando questão e inventário de tópicos divergem |
| B-G1, D4 | a discursiva recebeu formato de alternativa e não resolveu os itens a/b | preservar o tipo da questão no roteamento e na geração |

## Interpretação

Os três smokes demonstram interoperabilidade no nível de protocolo. O mesmo
cliente descobriu disciplinas e tópicos diferentes, realizou consultas e
recuperou chunks por identificador sem lógica específica de parceiro.

O desempenho de conteúdo depende de uma segunda camada de compatibilidade. A
prova pode cobrir uma área mais ampla que a disciplina do corpus, e a busca pode
retornar um trecho tematicamente próximo sem sustentar a afirmação necessária.
Por isso, acerto objetivo e qualidade da citação são registrados separadamente.
Os resultados indicam três melhorias prioritárias: usar o inventário de tópicos
como barreira de escopo, reforçar o tópico ativo no reranqueamento e preservar o
tipo da questão até o formato final da resposta.

As provas ENADE são públicas, portanto a acurácia não mede desempenho em dados
necessariamente inéditos. A avaliação de sustentação reduz essa ambiguidade ao
verificar se a resposta pode ser reconstruída a partir do corpus conectado. A
proveniência mantém URL, `chunk_id` e `corpus_hash`; os enunciados completos não
são republicados no repositório.

## Artefatos principais

- contrato e Fase 1: `evaluation/contract/` e `evaluation/structural/`;
- B-P7: `evaluation/interop/b_p7/`;
- B-P8: `evaluation/interop/b_p8/`;
- B-G1: `evaluation/interop/calculo2_b_g1/`;
- síntese navegável: `evaluation/interop/README.md`;
- relatório final: `RELATORIO.pdf`.
