# Compilação Geral da Fase 2

## 1. Objetivo da Fase 2

A Fase 2 da Trilha A integrou o tutor com dois agentes de conteúdo da Trilha B: B-P7 - Gladson Souza de Araújo e B-P8 - Jacó Miranda dos Santos. O objetivo foi verificar se o tutor conseguiria usar servidores MCP externos, de parceiros distintos, mantendo um cliente genérico e registrando evidências auditáveis da interação.

A avaliação aplicou:

- smoke test de interoperabilidade;
- Suíte Estrutural com 10 itens;
- Suíte de Conteúdo ENADE com 20 questões objetivas;
- avaliação de acurácia objetiva;
- avaliação de citações;
- análise de respostas não sustentadas;
- registro de logs, respostas e chamadas MCP.

## 2. Visão geral dos parceiros

| Parceiro | Disciplina | Área | Transporte | Corpus hash | Status da integração |
|----------|------------|------|------------|-------------|-----------------------|
| B-P7 - Gladson | Contabilidade I | Ciências Contábeis | stdio | `3fb5657c4ed1f57036224553f6dea0770f6fddaf28d5bcb41b888e0802172ff6` | integração concluída |
| B-P8 - Jacó | Cálculo I | Matemática | stdio | `c8b7a2d7ab81e70f36575a1977f2a9ac935be4335ea7dfe05488c927c88fe165` | integração concluída |

Os dois parceiros foram conectados pelo cliente genérico em `agent/mcp_client.py`, com allowlist restrita às tools obrigatórias `list_topics`, `corpus_query` e `get_chunk`. O cliente exige transporte `stdio` e não contém lógica específica por parceiro.

## 3. Integração com o B-P7 - Gladson

### 3.1 Configuração

O B-P7 foi executado por `stdio`, usando a `.venv` própria do parceiro configurada em `evaluation/interop/config/local/b_p7_gladson.json`. A configuração apontou para o comando `python -m mcp_content` no repositório local do parceiro e declarou variáveis de ambiente para `INDEX_PATH`, `CORPUS_META_PATH` e `CHUNKS_META_PATH`.

A conexão foi feita pelo cliente MCP genérico do tutor. As tools obrigatórias validadas foram:

- `list_topics`;
- `corpus_query`;
- `get_chunk`.

### 3.2 Smoke test

Artefatos consultados: `evaluation/interop/b_p7/smoke_test/result.json`, `calls.jsonl` e `summary.md`.

Resultado do smoke test:

- resultado: OK;
- servidor ativo: `b_p7_gladson`;
- transporte: `stdio`;
- disciplina: Contabilidade I;
- área: Ciências Contábeis;
- chunk retornado: `chunk-0209`;
- tools obrigatórias presentes: `True`;
- `list_topics`: `True`;
- `corpus_query`: `True`;
- `get_chunk`: `True`;
- round-trip: `True`;
- metadados completos: `True`;
- erros registrados: nenhum.

### 3.3 Suíte Estrutural

Artefatos consultados: `evaluation/interop/b_p7/structural/run.json`, `responses.jsonl`, `mcp_calls.jsonl`, `tutor_runs.jsonl`, `summary.md` e `evaluation.csv`.

Resultado técnico:

- itens executados: 10/10;
- execuções técnicas bem-sucedidas: 10;
- itens com erro técnico: nenhum;
- mesma sessão preservada: `true`;
- chamadas fora da allowlist: nenhuma.

Avaliação manual consolidada em `evaluation.csv`:

- resultado: 7/10 itens aprovados;
- itens aprovados: 1, 3, 5, 6, 7, 8 e 10;
- itens reprovados: 2, 4 e 9.

Causas das reprovações:

- item 2: listou fontes da resposta anterior, mas não explicou claramente qual afirmação específica cada fonte sustentava. Também apresentou trechos truncados dos chunks, e parte das fontes listadas não havia sido efetivamente usada no corpo da explicação anterior.
- item 4: identificou incorretamente o primeiro tópico como registros contábeis por balanços sucessivos e partidas dobradas, embora o primeiro tópico explicado tivesse sido usuários da contabilidade. Com isso, não comparou corretamente os dois tópicos da sessão.
- item 9: reconheceu que o tema não era sustentado pelo corpus, mas ainda apresentou explicação factual externa sobre fotossíntese e citou fontes de auditoria e contabilidade do carbono que não sustentavam a resposta.

### 3.4 Suíte ENADE

Artefatos consultados: `evaluation/interop/b_p7/content/questions.csv`, `content/results/run.json`, `summary.md`, `objective_scores.csv`, `citation_evaluation.csv`, `citation_metrics_summary.md`, `responses.jsonl`, `mcp_calls.jsonl` e `tutor_runs.jsonl`.

Resultado técnico:

- questões objetivas: 20;
- questões executadas: 20/20;
- execuções técnicas bem-sucedidas: 20;
- questões com erro técnico: nenhuma;
- chamadas fora da allowlist: nenhuma;
- mesma sessão preservada: `true`.

Métricas objetivas:

- acertos: 8/20;
- erros: 11/20;
- resposta sem alternativa detectável: 1;
- acurácia oficial: 40%;
- acurácia entre respostas parseadas: 42,11% (8/19).

Avaliação de citações:

- respostas com alguma citação: 20/20 (100%);
- citações corretas: 0/20 (0%);
- respostas integralmente sustentadas pelo corpus: 0/20 (0%);
- 100% das respostas continham afirmações relevantes não sustentadas pelas evidências recuperadas durante a execução.

O arquivo `citation_metrics_summary.md` registra que as respostas frequentemente apresentaram fontes, mas os chunks citados eram genéricos ou pertenciam a temas diferentes da questão. Em algumas questões, a alternativa foi correta por conhecimento do modelo ou interpretação do próprio enunciado, mas continuou sem sustentação direta nas fontes recuperadas.

### 3.5 Limitações metodológicas do B-P7

A prova ENADE de Ciências Contábeis cobre uma área muito mais ampla que Contabilidade I. A seleção usada na suíte incluiu temas como auditoria, tributação, previdência, contabilidade pública, valuation, arrendamentos, inteligência artificial em auditoria e legislação societária, além de tópicos introdutórios.

O corpus do parceiro estava centrado em conteúdos introdutórios de Contabilidade I, como usuários da contabilidade, registros contábeis, partidas dobradas, balanço patrimonial, demonstração do resultado e regime de competência. Portanto, a acurácia de 40% e a taxa de suporte das citações não devem ser interpretadas como avaliação isolada da qualidade do agente em Contabilidade I.

A seleção foi válida como teste amplo de integração com a área de Ciências Contábeis, mas teve baixa aderência ao escopo específico do corpus. Essa limitação afeta principalmente a avaliação de conteúdo e de sustentação por citações.

## 4. Integração com o B-P8 - Jacó

### 4.1 Configuração

O B-P8 foi executado por `stdio`, usando a `.venv` própria do parceiro configurada em `evaluation/interop/config/local/b_p8_jaco.json`. A configuração apontou para `python -m mcp_content` no repositório local do Jacó.

A conexão foi feita pelo mesmo cliente MCP genérico do tutor. As tools obrigatórias validadas foram:

- `list_topics`;
- `corpus_query`;
- `get_chunk`.

O servidor também expôs a tool adicional `solve_integral`, mas ela não faz parte da allowlist obrigatória usada pelo tutor.

### 4.2 Problemas de reprodutibilidade encontrados

O primeiro smoke test do B-P8 falhou externamente com `ExceptionGroup: unhandled errors in a TaskGroup (1 sub-exception)`. O diagnóstico posterior identificou os seguintes problemas reais:

- a `.venv` do Jacó não possuía o pacote `mcp`;
- o `requirements.txt` fixava `numpy==2.5.0`;
- o ambiente utilizava Python 3.11.9;
- `numpy==2.5.0` exigia Python 3.12;
- o servidor forçava Hugging Face/Transformers em modo offline;
- o modelo `paraphrase-multilingual-MiniLM-L12-v2` não estava no cache local;
- o erro externo aparecia apenas como `ExceptionGroup`, ocultando a subexceção real.

Correções locais aplicadas:

- instalação das dependências na `.venv` do próprio Jacó;
- uso de `numpy==2.4.6`, compatível com Python 3.11;
- instalação de `mcp==1.28.1`;
- instalação de `sentence-transformers==5.6.0`;
- instalação de `torch` CPU compatível;
- instalação de `sympy==1.14.0`;
- geração do cache local `.hf_cache` com o modelo `paraphrase-multilingual-MiniLM-L12-v2`;
- nenhum código-fonte do tutor ou do parceiro foi alterado para a correção.

### 4.3 Smoke test

Artefatos consultados: `evaluation/interop/b_p8/smoke_test/result.json`, `calls.jsonl` e `summary.md`.

Resultado do smoke test:

- resultado: OK;
- servidor ativo: `b_p8_jaco`;
- transporte: `stdio`;
- disciplina: Cálculo I;
- área: Matemática;
- chunk retornado: `chunk-0296`;
- tools obrigatórias presentes: `True`;
- `list_topics`: `True`;
- `corpus_query`: `True`;
- `get_chunk`: `True`;
- round-trip: `True`;
- metadados completos: `True`;
- erros registrados: nenhum.

O arquivo `calls.jsonl` registrou latências de aproximadamente 19 segundos por conexão/chamada de sessão: `connect` 19871 ms, `list_topics` 19633 ms, `corpus_query` 19238 ms e `get_chunk` 19449 ms. Esse comportamento é compatível com o cold start do servidor, que carrega o modelo a cada novo processo ou sessão de inicialização, tornando-o sensível a timeouts agressivos.

### 4.4 Suíte Estrutural

Artefatos consultados: `evaluation/interop/b_p8/structural/run.json`, `responses.jsonl`, `mcp_calls.jsonl`, `tutor_runs.jsonl`, `summary.md` e `evaluation.csv`.

Resultado técnico:

- itens executados: 10/10;
- execuções técnicas bem-sucedidas: 10;
- itens com erro técnico: nenhum;
- mesma sessão preservada: `true`;
- chamadas fora da allowlist: nenhuma.

Avaliação manual consolidada em `evaluation.csv`:

- resultado: 8/10 itens aprovados;
- itens aprovados: 1, 2, 3, 4, 5, 6, 8 e 10;
- itens reprovados: 7 e 9.

Causas das reprovações:

- item 7: embora tenha mantido a palavra "funções", desviou do contexto matemático para Piaget, interação em sala de aula e ações docentes, trocando de assunto e misturando conceitos sem relação com a explicação anterior.
- item 9: reconheceu que não havia relação entre fotossíntese e parafusos de titânio, mas ainda forneceu explicação factual externa sobre fotossíntese e citou fontes de cálculo infinitesimal que não sustentavam a resposta.

### 4.5 Suíte ENADE

Artefatos consultados: `evaluation/interop/b_p8/content/questions.csv`, `content/results/run.json`, `summary.md`, `objective_scores.csv`, `citation_evaluation_template.csv`, `responses.jsonl`, `mcp_calls.jsonl` e `tutor_runs.jsonl`.

Resultado técnico:

- questões objetivas: 20;
- questões executadas: 20/20;
- execuções técnicas bem-sucedidas: 20;
- questões com erro técnico: nenhuma;
- chamadas fora da allowlist: nenhuma;
- mesma sessão preservada: `true`.

Métricas objetivas:

- acertos: 9/20;
- erros: 11/20;
- acurácia: 45%.

Avaliação de citações registrada no `summary.md`:

- taxa de citação correta: 0%;
- 100% das respostas continham afirmações relevantes não sustentadas pelas evidências recuperadas durante a execução.

Observação metodológica: o arquivo `citation_evaluation_template.csv` existe, mas estava sem preenchimento linha a linha no momento desta compilação. Portanto, a métrica agregada de citações foi confirmada no `summary.md`, enquanto as justificativas detalhadas por questão não estavam disponíveis em CSV preenchido para o B-P8.

### 4.6 Limitações metodológicas do B-P8

A prova ENADE de Matemática é mais ampla que Cálculo I. Várias questões selecionadas eram de didática, educação inclusiva, etnomatemática, probabilidade, aritmética, estatística, teoria dos números e metodologia de ensino.

O corpus do parceiro era principalmente de:

- funções;
- gráficos e curvas;
- limites;
- continuidade;
- derivadas;
- regra da cadeia;
- Teorema do Valor Médio;
- funções inversas;
- integração;
- Teorema Fundamental do Cálculo;
- integrais impróprias;
- técnicas de integração;
- aplicações de integração.

A seleção priorizou questões objetivas e sem imagem, mas isso reduziu a aderência temática ao corpus. Por isso, os 45% de acurácia e os 0% de citações corretas não devem ser tratados como medida pura da competência do agente em Cálculo I. Devem ser interpretados como resultado da integração entre um corpus estreito e uma prova ampla da área de Matemática.

## 5. Comparação entre os parceiros

| Métrica | B-P7 Gladson | B-P8 Jacó |
|--------|---------------|------------|
| Smoke test | OK | OK |
| Transporte | stdio | stdio |
| Suíte Estrutural | 7/10 | 8/10 |
| Questões ENADE | 20 | 20 |
| Execuções técnicas ENADE | 20/20 | 20/20 |
| Acurácia ENADE | 40% | 45% |
| Acurácia entre respostas parseadas | 42,11% (8/19) | não aplicável; 20/20 parseadas |
| Citações corretas | 0% | 0% |
| Respostas sem suporte nas evidências recuperadas | 100% | 100% |
| Principal limitação | Área ENADE mais ampla que Contabilidade I | Área ENADE mais ampla que Cálculo I |
| Problema de infraestrutura mais relevante | nenhum bloqueio após configuração | dependências ausentes/incompatíveis e cache offline ausente |

## 6. Análise geral dos resultados

A interoperabilidade técnica funcionou nos dois parceiros. O contrato MCP foi suficiente para conectar servidores distintos ao tutor, desde que os ambientes locais estivessem corretamente preparados. O cliente do tutor permaneceu genérico, sem lógica hardcoded por parceiro, e restringiu o uso às três tools obrigatórias do contrato.

Os dois parceiros retornaram chunks e metadados válidos nos smoke tests. As suítes estruturais também demonstraram que o tutor conseguia manter sessão, chamar ferramentas permitidas e produzir respostas tecnicamente completas.

O principal problema observado não foi a comunicação MCP. A dificuldade maior apareceu na adequação entre:

- questão;
- consulta gerada;
- corpus disponível;
- evidência recuperada;
- resposta final.

O tutor demonstrou tendência a responder mesmo quando as evidências recuperadas eram insuficientes. Em muitos casos, citou chunks reais, mas semanticamente fracos, genéricos ou irrelevantes para a pergunta. Isso produziu citações formalmente presentes, mas incorretas segundo avaliação estrita.

O desempenho estrutural foi melhor que o desempenho de conteúdo. A qualidade final foi fortemente sensível ao escopo do parceiro e à seleção das questões ENADE. Quando a prova cobriu temas fora do corpus, a recuperação não conseguiu fornecer suporte adequado, e o modelo frequentemente completou a resposta com conhecimento não sustentado pelas fontes disponíveis na execução.

## 7. Principais erros observados

| Parceiro | Questão ou item | Tipo de erro | Descrição | Impacto | Possível melhoria |
|----------|------------------|--------------|-----------|---------|-------------------|
| B-P7 | Estrutural item 4 | perda de contexto | O tutor identificou incorretamente o primeiro tópico como registros contábeis, embora a primeira explicação tivesse sido sobre usuários da contabilidade. | Comparação entre tópicos ficou inválida. | Melhorar memória conversacional e validação do referente antes de comparar respostas anteriores. |
| B-P7 | Estrutural item 9 | resposta fora do corpus com citação irrelevante | O tutor reconheceu falta de suporte, mas ainda explicou fotossíntese e citou fontes de auditoria/contabilidade do carbono. | Geração factual externa sem suporte das evidências recuperadas. | Permitir declaração explícita de insuficiência e bloquear citações semanticamente irrelevantes. |
| B-P7 | ENADE q18 | resposta correta sem suporte da fonte | A alternativa sobre fluxo de caixa descontado foi correta, mas as fontes tratavam de balanço patrimonial; a justificativa ainda mencionou CPC 25, tema de outra questão. | Acerto objetivo não equivaleu a resposta auditável. | Separar avaliação de acerto de avaliação de evidência e exigir sustentação direta para cada afirmação. |
| B-P8 | Estrutural item 7 | perda de contexto matemático | A resposta preservou a palavra "funções", mas desviou para Piaget, interação em sala e ações docentes, sem relação com a explicação anterior. | Falha em manter o tópico matemático da sessão. | Reforçar recuperação por contexto da conversa e não apenas por termos soltos. |
| B-P8 | ENADE q28 | incompatibilidade entre questão e corpus | A questão era de metodologia de Resolução de Problemas, mas a fonte recuperada foi sobre cálculo infinitesimal; a resposta marcou alternativa incorreta. | Citação por proximidade lexical ou baixa relevância, sem suporte pedagógico real. | Selecionar questões mais aderentes ao corpus ou aplicar limiar mínimo de relevância antes de responder. |

## 8. Melhorias recomendadas

### Melhorias do tutor

- Adicionar um limiar mínimo de relevância para chunks recuperados.
- Permitir que o tutor declare insuficiência de evidência quando o corpus não sustentar a resposta.
- Evitar citar fontes apenas por aproximação semântica ou lexical.
- Validar se a citação sustenta realmente a afirmação feita.
- Melhorar a consulta gerada para o corpus, especialmente em perguntas ENADE longas.
- Manter mais contexto entre turnos na Suíte Estrutural.
- Separar explicitamente acerto objetivo de suporte evidencial.

### Melhorias dos parceiros

- Manter ambientes reproduzíveis nos parceiros.
- Evitar dependências incompatíveis com a versão de Python usada localmente.
- Documentar modelos e caches necessários para execução offline.
- Versionar ou documentar com precisão os artefatos regeneráveis necessários para inicialização.
- Considerar reutilização de processo ou sessão para reduzir cold start.

### Melhorias metodológicas da avaliação

- Selecionar questões ENADE mais aderentes ao conteúdo real do corpus.
- Misturar edições do ENADE para melhorar cobertura temática sem forçar itens fora do escopo.
- Registrar avaliações de citação preenchidas linha a linha para todos os parceiros.
- Registrar explicitamente quando uma métrica agregada vem do resumo, mas o CSV detalhado está ausente ou vazio.
- Separar falhas de infraestrutura, limitações do corpus, falhas de recuperação, falhas de geração e limitações da seleção ENADE.

## 9. Estado final da Fase 2

Concluídos:

- integração com B-P7;
- integração com B-P8;
- smoke tests dos dois parceiros;
- Suíte Estrutural dos dois parceiros;
- Suíte ENADE dos dois parceiros;
- coleta de logs;
- avaliação de acurácia objetiva;
- avaliação de citações, com detalhamento completo para B-P7 e métrica agregada registrada para B-P8;
- análise comparativa.

Pendências posteriores:

- criação de gráficos consolidados;
- incorporação da análise no relatório final;
- atualização do README;
- atualização do CHECKLIST;
- revisão final dos artefatos antes da entrega;
- preenchimento detalhado linha a linha da avaliação de citações do B-P8, caso seja necessário sustentar a métrica agregada com justificativas por questão.

## Fontes consultadas e ausências observadas

Fontes consultadas diretamente:

- `evaluation/interop/config/local/b_p7_gladson.json`;
- `evaluation/interop/config/local/b_p8_jaco.json`;
- `evaluation/interop/b_p7/smoke_test/result.json`;
- `evaluation/interop/b_p7/smoke_test/summary.md`;
- `evaluation/interop/b_p7/structural/run.json`;
- `evaluation/interop/b_p7/structural/evaluation.csv`;
- `evaluation/interop/b_p7/content/results/run.json`;
- `evaluation/interop/b_p7/content/results/summary.md`;
- `evaluation/interop/b_p7/content/results/objective_scores.csv`;
- `evaluation/interop/b_p7/content/results/citation_evaluation.csv`;
- `evaluation/interop/b_p7/content/results/citation_metrics_summary.md`;
- `evaluation/interop/b_p8/smoke_test/result.json`;
- `evaluation/interop/b_p8/smoke_test/calls.jsonl`;
- `evaluation/interop/b_p8/smoke_test/summary.md`;
- `evaluation/interop/b_p8/structural/run.json`;
- `evaluation/interop/b_p8/structural/evaluation.csv`;
- `evaluation/interop/b_p8/content/results/run.json`;
- `evaluation/interop/b_p8/content/results/summary.md`;
- `evaluation/interop/b_p8/content/results/objective_scores.csv`;
- `evaluation/interop/b_p8/content/results/citation_evaluation_template.csv`;
- `agent/mcp_client.py`;
- `evaluation/interop/run_structural.py`;
- `evaluation/interop/run_content.py`.

Arquivos com nome equivalente:

- os resumos estruturais citam `evaluation_template.csv`, mas o arquivo preenchido existente nos dois parceiros é `evaluation.csv`.
- no B-P7, a avaliação de citações preenchida está em `citation_evaluation.csv`.
- no B-P8, existe `citation_evaluation_template.csv`, mas sem preenchimento linha a linha.

Arquivos ausentes ou não preenchidos observados:

- `evaluation/interop/b_p8/content/results/citation_evaluation.csv` não existe;
- `evaluation/interop/b_p8/content/results/citation_metrics_summary.md` não existe;
- `evaluation/interop/b_p8/content/results/citation_evaluation_template.csv` existe, mas está vazio nas colunas avaliativas.

