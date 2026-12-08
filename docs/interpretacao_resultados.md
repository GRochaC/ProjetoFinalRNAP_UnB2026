# Interpretação dos resultados — etapa 8

Consolidação em 7 de dezembro de 2026, no escopo básico acordado: comparação
descritiva, exemplos de erros, custos disponíveis e limitações. Não foram
realizados novos ajustes de modelos, limiares ou rótulos a partir do teste.

## Resultado principal

Com 50 serviços de treinamento por estratégia e repetição, a seleção por
diversidade semântica apresentou macro-F1 médio de **0,6550**, contra **0,6227**
da seleção aleatória, nos mesmos 200 serviços de teste. O ganho médio foi de
**0,0322**, ou **3,22 pontos percentuais**, com vantagem em duas das três sementes.

| Semente | Aleatório | Diversidade | Diferença |
|---|---:|---:|---:|
| 67 | 0,6470 | 0,6237 | −0,0233 |
| 42 | 0,5779 | 0,6768 | +0,0989 |
| 69 | 0,6433 | 0,6643 | +0,0211 |

O desvio padrão amostral foi 0,0389 para aleatório, 0,0277 para diversidade e
0,0618 para as diferenças pareadas. A semente 42 reúne o melhor resultado da
diversidade e o pior do aleatório. A variação observada impede tratar o ganho
como uniforme. Com apenas três pares, a análise é descritiva, sem conclusão de
significância estatística ou intervalo de confiança. As sementes variam seleção
e treinamento simultaneamente; não é possível separar esses efeitos.

## Resultados por critério

| Critério | F1 médio aleatório | F1 médio diversidade | Diferença |
|---|---:|---:|---:|
| Termo técnico sem explicação | 0,7154 | 0,7496 | +0,0342 |
| Sigla sem apresentação prévia | 0,8342 | 0,8291 | −0,0051 |
| Inversão da ordem direta | 0,3186 | 0,3862 | +0,0676 |

O ganho médio se concentra em termos técnicos e inversão da ordem direta.
Siglas apresentam pequena queda média. Inversão permanece o critério de menor
F1 nas duas estratégias.

A distribuição dos rótulos ajuda a contextualizar os resultados: o teste tem
112 positivos de termos técnicos (56%), 140 de siglas (70%) e 24 de inversão
(12%). Um classificador que sempre prevê positivo obteria F1 de 0,7179, 0,8235
e 0,2143, respectivamente. Essa referência simples mostra por que um F1 alto
em siglas, isoladamente, não comprova boa discriminação.

Em particular, diversidade/semente 42 marcou sigla sem apresentação nos 200
serviços: 140 verdadeiros positivos e 60 falsos positivos, com F1 de 0,8235.
Seu melhor macro-F1 não significa que tenha aprendido bem todos os critérios.

## Análise ilustrativa de erros e acertos

Os casos abaixo foram apresentados e discutidos por Guilherme com apoio do
agente. Não constituem amostra aleatória nem classificação exaustiva dos erros;
servem para ilustrar dificuldades em relação às anotações de referência.

| Modelo | ID | Resultado e interpretação |
|---|---:|---|
| Diversidade/42 | 2958 | Falso negativo em termo técnico. A anotação destaca “Alvará Judicial”, sem explicação na entrada. A predição por serviço não revela quais expressões foram reconhecidas individualmente. |
| Diversidade/42 | 2986 | Falsos positivos em termo técnico e sigla. Abreviações e grafia fragmentada no título são possíveis fatores de confusão, sem demonstração causal. O erro de sigla também integra a tendência desse modelo de marcar todas as entradas como positivas. |
| Diversidade/42 | 3915 | Falso positivo em sigla, apesar da apresentação explícita “Carteira de Matrícula Consular (CMC)”. Não há evidência de que a falha decorra do limite de contexto. |
| Diversidade/69 | 43 | Verdadeiro positivo em inversão. A entrada contém “é requerido um endosso específico”, com sujeito posposto, e outras inversões. O acerto não permite identificar qual ocorrência sustentou a decisão. |
| Diversidade/69 | 1679 | Falsos negativos em termo técnico e inversão. O texto contém o uso especializado de “agravos” e a construção “podem ser utilizados exames complementares”, com sujeito posposto. |

Os dois últimos casos mostram acerto e falha em entradas que contêm passivas
com sujeito posposto. Isso descreve uma dificuldade, mas não isola sua causa.
A menor frequência do critério sintático pode ter contribuído para o baixo
desempenho. Dúvidas de anotação documentadas também tornam plausível investigar
a ambiguidade, mas não foi medida concordância independente que permita
quantificar seu efeito.

Uma conferência simples dos positivos nos subconjuntos de 50 serviços mostra:

| Semente | Estratégia | Termo técnico | Sigla | Inversão |
|---|---|---:|---:|---:|
| 67 | Aleatório | 29 | 32 | 12 |
| 67 | Diversidade | 29 | 39 | 8 |
| 42 | Aleatório | 27 | 37 | 11 |
| 42 | Diversidade | 28 | 42 | 9 |
| 69 | Aleatório | 33 | 38 | 5 |
| 69 | Diversidade | 32 | 36 | 8 |

A diversidade não selecionou mais positivos de inversão em todas as sementes.
Na semente 42, obteve maior F1 nesse critério mesmo com menos positivos de
treinamento. Logo, as contagens não explicam sozinhas a diferença; variedade de
construções, composição dos exemplos e variação do treinamento permanecem
hipóteses. Não foi realizada revisão completa por construção sintática, assunto,
órgão ou redundância, nem análise de similaridade entre treino e teste.

## Custos registrados

| Operação | Tempo registrado | Alcance da medição |
|---|---:|---|
| Geração dos embeddings dos 4.939 candidatos, em CPU | 314,06 s (5 min 14 s) | Execução de geração, incluindo preparação e carregamento; vetores reutilizados nas três seleções. |
| Sorteio aleatório, sementes 67/42/69 | 0,000066 / 0,000043 / 0,000047 s | Apenas sorteio; não inclui leitura, conferências e exportação. |
| Seleção por diversidade, sementes 67/42/69 | 2,2663 / 2,2867 / 2,2393 s | Agrupamento e escolha de representantes, com embeddings prontos. |
| Script de seleção, três pares | 6,93 s | Inclui preparação e conferências registradas; não inclui a geração dos embeddings. Não somar novamente os tempos individuais a esse total. |
| Treinamento/validação, três execuções aleatórias | 4.862,18 s (1 h 21 min 2 s) | Soma dos tempos registrados nos resumos; inclui validação e salvamentos. |
| Treinamento/validação, três execuções por diversidade | 6.061,57 s (1 h 41 min 2 s) | Mesmo tipo de registro, com diferenças de I/O e recuperação local. |
| Inferência no teste, seis execuções em CPU | 956,33 s (15 min 56 s) | Apenas loops de inferência; exclui auditoria, carregamento, tokenização e exportação. |

A diversidade exige a etapa adicional de embeddings, além do agrupamento.
Os tempos de treinamento não medem apenas cálculo e não permitem atribuir a
diferença de duração à estratégia de seleção. A soma dos registros não representa
o tempo total de trabalho, das sessões do Colab ou das tentativas interrompidas.
O relato parcial de 2 h 24 min não foi usado como duração final.

O orçamento foi igualado em número de exemplos, não em tokens nem esforço de
leitura. As seis seleções correspondem a 300 posições de treinamento, mas a
união contém 241 serviços únicos, cujos rótulos foram reutilizados quando houve
sobreposição. Validação e teste somam outros 400 serviços, além do piloto.
O custo humano completo de anotação e revisão não foi medido e não pode ser
estimado pelos tempos de IA. Não há medição de custo monetário consolidado.

## Limitações e conclusão

As três repetições e o teste comum de 200 serviços limitam a generalização.
Os rótulos foram produzidos por IA com adjudicações humanas, sem anotação humana
independente; vieses compartilhados podem afetar treino e avaliação. A divisão
evita compartilhar a mesma página e textos exatamente iguais, mas não elimina
páginas semelhantes em partições distintas. Esse risco não comprova vazamento
nem explica especificamente a queda da diversidade na semente 67.

A análise qualitativa foi limitada aos exemplos discutidos. Não permite afirmar
que a diversidade cobriu mais assuntos ou órgãos, reduziu redundância ou que
esses fatores causaram o ganho. O uso de um único orçamento também não demonstra
economia de anotações em comparação com outros tamanhos de treinamento.

**Resposta à pergunta do projeto:** neste experimento, selecionar 50 exemplos
por diversidade semântica foi favorável, em média, à identificação dos problemas
linguísticos, em comparação com o sorteio de 50 exemplos. O ganho se concentrou
em termos técnicos e inversão da ordem direta, sem vantagem média em siglas.
A evidência é descritiva e restrita a este corpus, protocolo, modelo e orçamento;
não estabelece superioridade geral nem redução comprovada do esforço humano.

## Fontes locais

- [Conferência do teste](../data/retorno_colab/verificacao_teste.json) e previsões no ZIP de teste em `data/retorno_colab/`.
- [Metadados de seleção](../data/selecoes/metadados.json) e [embeddings](../data/embeddings/blocos_v1/metadados.json).
- [Subconjuntos rotulados](../data/treinamento/preparado_v1/).
- [Relatório de anotação do treinamento](relatorio_anotacao_treinamento.md) e [avaliação](relatorio_anotacao_avaliacao.md).
