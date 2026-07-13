# Suíte de Conteúdo ENADE - B-G1 Cálculo II

## Identificação

- Dupla responsável pelo trabalho: Gabriel Rafael e Matheus Henrique.
- Parceiro: `b_g1`.
- Disciplina: Cálculo II.
- Área: Matemática - Licenciatura.
- Corpus hash: `6c909c2b29bfe55fc5ad5bf1870b9002e682e2dce02439209f49ff6404c30d65`.
- Modelo do tutor: `qwen2.5-7b-instruct-mlx`, temperatura 0.
- Executor do tutor: Matheus Henrique, via LM Studio local.
- Edições efetivamente usadas: ENADE 2021 Matemática Licenciatura e ENADE 2014 Matemática Bacharelado.

O README e o manifesto do parceiro indicam 2021 e 2017, mas a curadoria aponta para 2021 e 2014. A execução seguiu os 20 itens efetivamente curados: 19 questões objetivas e a D4 discursiva de 2021.

## Execução técnica

- Questões executadas: 20/20.
- Questões objetivas: 19.
- Questões discursivas: 1.
- Execuções técnicas bem-sucedidas: 20.
- Alternativas extraídas nas objetivas: 19/19.
- Sessão MCP persistente: sim.
- Chamadas de tools não permitidas: nenhuma.
- Erros de transporte: nenhum.

Os enunciados completos foram mantidos apenas em `content/local/question_texts.json`, ignorado pelo Git. O catálogo versionável contém somente edição, número, tópico, gabarito e links oficiais.

## Métricas objetivas

- Acertos: **0/19**.
- Respostas indeterminadas: **19/19**.
- Acurácia: **0%**.
- Taxa de respostas indeterminadas: **100%**.

Nas objetivas, o tutor adotou a política conservadora da skill `tutor-simulado`: escolheu `indeterminada` sempre que os trechos recuperados não sustentavam claramente uma alternativa. Mesmo itens relacionados ao corpus falharam porque a recuperação retornou fragmentos genéricos, truncados ou semanticamente distantes da pergunta.

## Métricas da discursiva D4

- BERTScore Precision: **0,513701**.
- BERTScore Recall: **0,486785**.
- BERTScore F1: **0,499881**.
- Médias das avaliações humanas independentes de Gabriel Rafael e Matheus Henrique:
  - utilidade: **1,0/5**;
  - coerência: **1,5/5**;
  - fidelidade ao padrão de resposta: **1,0/5**;
  - adequação do tom: **1,0/5**.

O tutor tratou incorretamente a D4 como uma questão objetiva e não resolveu os itens a/b. Gabriel Rafael registrou notas `(1, 2, 1, 1)` e Matheus Henrique registrou `(1, 1, 1, 1)`; a resposta foi classificada como não atendida. A concordância exata foi de **3/4 dimensões (75%)**, com divergência de um ponto somente em coerência.

## Citações e alucinação

- Respostas com citação: **20/20 (100%)**.
- Respostas com citação correta: **0/20 (0%)**.
- Respostas plenamente sustentadas: **0/20 (0%)**.
- Respostas com alucinação factual: **0/20 (0%)**.

Para esta auditoria, declarar indeterminação nas objetivas não foi classificado como alucinação quando o tutor não acrescentou uma solução ou afirmação matemática factual. Na D4, a resposta também não apresentou solução para os itens a/b. As fontes foram classificadas como incorretas porque não sustentavam a conclusão nem o conteúdo específico das questões. Assim, o experimento mostrou citações irrelevantes sem fabricação de respostas disciplinares.

## Casos representativos

1. **Q12/2014 - integral de superfície:** a busca retornou Lagrange, integral de linha e Schwarz, sem sustentar a integral do paraboloide.
2. **Q21/2014 - função de duas variáveis:** a recuperação concentrou-se no Teorema de Schwarz, sem analisar a continuidade da função apresentada.
3. **D4/2021 - limites e subsequências:** o tutor usou formato de alternativa, não resolveu os itens a/b e apresentou fontes que não sustentavam a resposta discursiva.
4. **Q28/2014 - Teorema de Green:** houve proximidade temática parcial, mas as evidências não cobriram conjuntamente as três afirmações e o tutor permaneceu indeterminado.
5. **Q33/2014 - superfície parametrizada:** os trechos recuperados tratavam de Schwarz e campos conservativos, não da primeira forma fundamental.

## Interpretação

A interoperabilidade de transporte permaneceu completa, mas a suíte de conteúdo revelou uma limitação severa na cadeia consulta-recuperação-evidência. O corpus inclui conteúdos de Cálculo II, porém vários chunks têm fórmulas mal preservadas e a busca não recuperou evidências específicas o bastante para a política estrita de resposta. Parte da seleção também envolve Cálculo I, EDO, formação pedagógica e geometria diferencial, fora do núcleo mais bem coberto pelo corpus.

O resultado objetivo de 0% não significa falha do protocolo MCP: significa que, sob a política de não responder sem suporte textual, o tutor preferiu a indeterminação nas 19 objetivas. Na discursiva, a limitação foi de formato e atendimento ao comando. Em conjunto, os resultados mostram transporte funcional, mas baixa efetividade de conteúdo nessa configuração.
