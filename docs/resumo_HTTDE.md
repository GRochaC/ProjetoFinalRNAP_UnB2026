# How to Train Data-Efficient LLMs

## Introdução
O pré-treinamento de LLMs talvez seja a tarefa mais intensiva em dados e recursos computacionais já realizada pela comunidade de aprendizado de máquina.

As leis de escala em forma de lei de potência preveem ganhos cada vez menores com o aumento da quantidade de dados ou do tamanho do modelo. Isso funciona como um limite gradual à qualidade dos modelos, pois obter novas melhorias apenas aumentando a escala se torna muito caro. Estudos em visão computacional indicam que priorizar exemplos importantes pode melhorar as constantes dessas leis de escala.

Estudos anteriores motivam a curadoria de dados em LLMs. No LIMA, o ajuste fino do LLaMA-65B com 1.000 prompts cuidadosamente selecionados produziu melhor alinhamento às preferências humanas que o uso de 52.000 exemplos sem filtragem. Já no pré-treinamento, um estudo com o OPT de 6,7 bilhões de parâmetros mostrou convergência até 20% mais rápida ao utilizar dados selecionados por amostragem estratificada por clusters.

Rotinas de curadoria de dados selecionam exemplos de treinamento com foco em qualidade, cobertura ou uma mistura dos dois. A pergunta da pesquisa é: "_Heurísticas de baixo custo computacional, como a maximização da cobertura, são suficientes para pré-treinar um LLM de estado da arte, ou há benefícios reais em amostradores caros que avaliam cuidadosamente a qualidade de cada exemplo?_"

A pergunta é crucial porque algoritmos de curadoria de dados podem melhorar a fronteira de Pareto entre quantidade de dados e qualidade do modelo, permitindo treinar modelos melhores com menos dados. A curadoria também permite explorar outras relações de compromisso (_tradeoffs_) entre tempo de treinamento, custo de inferência, esforço de coleta de dados e desempenho nas tarefas de aplicação.

Apesar do grande interesse da comunidade, análises em larga escala de estratégias de seleção e remoção de dados são raras, principalmente no pré-treinamento de LLMs, devido ao alto custo computacional. Uma comparação abrangente exige combinar diferentes tamanhos de modelo, taxas de amostragem e estratégias de seleção, além de realizar os ajustes finos necessários para avaliar o desempenho nas tarefas de aplicação.

Os autores levantam a hipótese de que os papéis de cobertura e qualidade dependem do estágio do treinamento, do tamanho do modelo e da taxa de amostragem. Para investigar esses fatores, propõem dois amostradores: o ASK-LLM prioriza exemplos de alta qualidade e informativos por meio da avaliação de um LLM auxiliar (_proxy_); o DENSITY busca maximizar a cobertura dos tópicos latentes do conjunto de dados por meio de uma amostragem diversificada.

As principais contribuições são:

- **ASK-LLM:** nos experimentos, consegue superar o treinamento com o conjunto completo mesmo após remover até 90% dos exemplos. Também melhora a eficiência durante o treinamento: a Figura 1 apresenta uma configuração com 60% dos dados que alcança desempenho melhor e ganho de velocidade de até 70% em relação ao treinamento com todos os dados.
- **Comparação abrangente:** avaliação de 22 estratégias de amostragem para pré-treinar T5-Small (60 milhões de parâmetros) e T5-Large (800 milhões), processando 524 bilhões de tokens por treinamento, com repetições dos dados do C4. A avaliação abrange 111 tarefas, totalizando 220 execuções de pré-treinamento e 1.100 de ajuste fino.
- **Resultados sobre qualidade e cobertura:** métodos voltados à cobertura frequentemente recuperam o desempenho obtido com todos os dados, enquanto o ASK-LLM, voltado à qualidade, frequentemente o supera. As análises também consideram a velocidade de convergência, as correlações entre as seleções dos amostradores e o efeito do custo da seleção sobre o desempenho, sustentando a utilidade de avaliar a qualidade dos dados com LLMs.

## Trabalhos relacionados

A seleção de dados possui uma literatura ampla, com técnicas de filtragem, remoção de ruído, amostragem por importância e construção de subconjuntos representativos. O artigo organiza os métodos principalmente em duas famílias:

- **Amostragem por cobertura:** procura representar a variedade de tópicos, gêneros e idiomas do conjunto de dados. Geralmente utiliza representações vetoriais (_embeddings_) para selecionar exemplos distantes entre si ou representantes de clusters. Inclui deduplicação semântica, otimização de cobertura e modelagem da distribuição dos dados.
- **Amostragem por qualidade:** atribui uma pontuação a cada exemplo e prioriza os mais bem avaliados. Pode usar perda, incerteza, discordância entre modelos, perplexidade ou semelhança com fontes consideradas de alta qualidade, como Wikipédia e livros.

Entre os métodos por cobertura, o SSL Prototypes remove exemplos próximos aos centroides, reduzindo a redundância de exemplos típicos. O SemDeDup remove duplicatas semânticas dentro de clusters, enquanto o D4 combina deduplicação e seleção por proximidade aos centroides. Essas técnicas podem incorporar tanto cobertura quanto critérios de qualidade ou remoção de valores atípicos.

A filtragem por perplexidade favorece textos previsíveis para um modelo auxiliar. Outros métodos, como Q-Classifier e DSIR, procuram aproximar a distribuição dos dados selecionados daquela de uma fonte de referência de alta qualidade. Trabalhos mais recentes também estudam a combinação de qualidade e diversidade e a definição das proporções de diferentes fontes no treinamento.

## Métodos

Os autores propõem dois métodos que enfatizam critérios distintos: o ASK-LLM avalia a qualidade contextual de cada texto, enquanto o DENSITY procura reduzir a redundância e ampliar a cobertura no espaço de representações. O primeiro exige uma inferência de LLM por exemplo; o segundo utiliza estimativas de densidade sobre embeddings, evitando o agrupamento explícito dos dados.

### ASK-LLM

Um LLM auxiliar ajustado para seguir instruções recebe o texto e uma pergunta sobre sua utilidade para o pré-treinamento. O prompt define um exemplo informativo como bem formatado, portador de conhecimento útil sobre o mundo e sem conteúdo prejudicial, racista ou sexista. A pontuação é a probabilidade atribuída ao token de resposta afirmativa:

$$
s(x) = P(\text{“yes”} \mid \operatorname{prompt}(x)).
$$

Após pontuar o conjunto inteiro, o método seleciona os exemplos com as maiores pontuações (_top-k_), sem reposição. Não é necessário treinar um avaliador especificamente para essa seleção.

A motivação é superar falhas da filtragem por baixa perplexidade: ela pode favorecer perguntas sem respostas e textos repetitivos que pouco informam, além de rejeitar textos úteis sobre assuntos raros por conterem combinações de palavras pouco prováveis. O ASK-LLM procura avaliar a utilidade do conteúdo dentro de seu contexto, em vez de apenas sua previsibilidade.

### DENSITY

Regiões densas do espaço de embeddings possuem muitos exemplos semelhantes; regiões esparsas podem conter tópicos raros, mas também ruído e valores atípicos. Para ampliar a cobertura, o DENSITY reduz a probabilidade de selecionar exemplos redundantes e aumenta a de selecionar exemplos de regiões pouco representadas.

A densidade local é estimada por uma soma de similaridades definida por um kernel:

$$
d(y) = \sum_{x \in D} k_{\lambda}(x,y),
$$

em que $D$ é o conjunto de embeddings e $\lambda$ controla a escala de suavização. Aproximações da soma reduzem a complexidade apresentada no artigo de $O(N^2)$ para $O(N\log N)$.

A seleção utiliza amostragem com probabilidade inversamente proporcional à densidade (_Inverse Propensity Sampling_, IPS): exemplos em regiões menos densas têm maior chance de entrar no subconjunto. Selecionar apenas as maiores ou menores densidades teve desempenho ruim, pois não preservou a cobertura.

### Relações entre os métodos

A perplexidade mede a probabilidade do texto segundo o modelo avaliador, carregando um viés em favor de sua distribuição de treinamento. O DENSITY mede a densidade do próprio conjunto a ser selecionado no espaço de embeddings. Já o ASK-LLM usa instruções e contexto para avaliar qualidade, podendo selecionar textos que seriam rejeitados por sua baixa probabilidade sob o modelo auxiliar.

Assim, perplexidade funciona principalmente como uma medida de dificuldade ou qualidade, ASK-LLM como uma avaliação contextual de qualidade, e DENSITY como uma medida de cobertura. Qualidade e cobertura não são necessariamente incompatíveis: o ASK-LLM pode também preservar tópicos raros, embora esse não seja seu objetivo explícito.

## Configuração experimental

São pré-treinados T5-Small (60M) e T5-Large (800M), ambos Transformers do tipo codificador-decodificador. O treinamento utiliza TPUv5e, lotes de 1.024 sequências de 512 tokens e um milhão de passos.

O conjunto C4, derivado de textos da web do Common Crawl e previamente filtrado por heurísticas, contém 184 bilhões de tokens. Os métodos selecionam 10%, 20%, 40%, 60% ou 80% dos dados. Todos os modelos processam aproximadamente 524 bilhões de tokens, em um regime de orçamento de treinamento constante (_iso-compute_). Portanto, subconjuntos menores são repetidos por mais épocas: cerca de 2,8 épocas com todos os dados, contra 28,4 com apenas 10%.

Essa configuração permite comparar a qualidade dos subconjuntos com o mesmo orçamento de treinamento. Usar 10% dos dados únicos não significa gastar apenas 10% da computação; a economia de treinamento é investigada separadamente pelas curvas de convergência.

Para pontuar qualidade, o ASK-LLM utiliza Flan-T5 de tamanhos Small a XXL e Gemma-7B ajustado para instruções. A filtragem por perplexidade utiliza T5 de Small a XXL, além de checkpoints intermediários do T5-Large. As demais estratégias incluem amostragem aleatória, DENSITY, SemDeDup, SSL Prototypes, Q-Classifier e DSIR.

A avaliação abrange 111 tarefas após ajuste fino: compreensão de linguagem (GLUE e SuperGLUE), sumarização (CNN/DailyMail), perguntas e respostas (SQuAD) e, após ajuste no FLANv2, conhecimento, raciocínio e perguntas e respostas em diferentes benchmarks. Também é medida a perplexidade em validação, incluindo um conjunto de fontes consideradas de alta qualidade.

Os autores propõem o **tamanho efetivo do modelo** para agregar os resultados: estima-se qual tamanho de um T5 treinado com todos os dados teria desempenho equivalente ao modelo avaliado. Para isso, ajustam curvas entre número de parâmetros e desempenho por tarefa e agregam as estimativas pela mediana, conforme o Apêndice E. Trata-se de uma equivalência estimada de desempenho, sem alterar o número real de parâmetros.

## Experimentos e resultados

### Qualidade dos dados e desempenho

O ASK-LLM supera a filtragem por perplexidade e os métodos de cobertura em desempenho agregado, inclusive quando os avaliadores comparados possuem o mesmo porte. Também apresenta convergência mais rápida que a filtragem por perplexidade. Os autores interpretam esses resultados como evidência da importância do contexto e das capacidades de avaliação do LLM auxiliar.

Na Tabela 1, com apenas 10% do C4, o T5-Large selecionado por ASK-LLM com Gemma-7B atinge tamanho efetivo de 1,5 bilhão de parâmetros, embora tenha apenas 800 milhões. O DENSITY alcança cerca de 802 milhões, próximo ao treinamento com todos os dados, e a amostragem aleatória chega a 713 milhões. A vantagem agregada do ASK-LLM não implica liderança em todas as métricas: o Q-Classifier, por exemplo, obtém os melhores resultados de GLUE e SuperGLUE nessa comparação.

### Quando o custo da avaliação compensa

Com proporções maiores de dados, especialmente a partir de 60%, alternativas mais baratas podem se aproximar do ASK-LLM. A avaliação por LLM se justifica principalmente para superar o desempenho do treinamento com todos os dados, removendo exemplos de baixa qualidade, ou para selecionar um subconjunto muito pequeno e informativo.

O custo de pontuação deve ser somado ao de treinamento. No exemplo dos autores, pontuar o C4 com T5-XL custa 10 horas de acelerador, enquanto o treinamento completo do T5-Large custa 24. Uma redução conservadora de 44% no treinamento, mantendo o desempenho de referência, resulta em custo total de aproximadamente $0{,}56 \times 24 + 10 = 23{,}44$ horas de acelerador. A economia inicial é pequena nesse caso, mas as pontuações podem ser reutilizadas em treinamentos posteriores.

A amostragem aleatória também se mostra uma referência competitiva. Portanto, uma estratégia de seleção mais complexa precisa demonstrar ganhos que justifiquem seu custo adicional.

### Tamanho do avaliador e diferenças entre seleções

Avaliadores ASK-LLM maiores tornam-se relativamente mais vantajosos conforme aumenta o tamanho do modelo a ser treinado. Esse padrão não aparece de forma consistente na filtragem por perplexidade. Ainda assim, avaliadores menores podem ser úteis: o ASK-LLM com Flan-T5-Base supera filtros de perplexidade de diferentes tamanhos na maioria das taxas de amostragem analisadas.

Uma análise da correlação de postos de Kendall em 500 mil exemplos revela pouca correlação entre as pontuações de ASK-LLM, perplexidade e DENSITY. Isso indica que os métodos selecionam dados segundo critérios distintos. O DENSITY favorece cobertura, a perplexidade privilegia dados familiares ao modelo auxiliar e o ASK-LLM favorece o conteúdo considerado útil segundo as instruções recebidas.

## Discussão

O custo de avaliar cada exemplo com um LLM pode ser amortizado pela reutilização das pontuações em múltiplos treinamentos. Os autores também sugerem aplicar filtros baratos antes dos avaliadores mais caros. O benefício depende do custo do avaliador, da redução necessária no treinamento e da possibilidade de reutilizar a seleção.

O uso de LLMs para selecionar dados é relacionado ao problema da degradação causada pelo treinamento recursivo com conteúdo gerado por modelos. Os autores argumentam que os vieses do ASK-LLM dependem mais do ajuste fino e do prompt do que apenas da distribuição de pré-treinamento do avaliador. A possibilidade de usar esses filtros para intervir nesse ciclo e permitir autoaperfeiçoamento é uma questão em aberto, não um resultado demonstrado pelo estudo.

Há sensibilidade ao prompt e ao LLM escolhido. Os autores observaram problemas de calibração com notas numéricas e escalas de avaliação, enquanto a probabilidade de resposta afirmativa apresentou comportamento mais robusto. Porém, não realizaram um estudo sistemático de variações do prompt. Avaliadores maiores tendem a distinguir melhor nuances de qualidade; avaliadores diferentes também podem produzir conjuntos com desempenho semelhante, mesmo discordando sobre exemplos individuais.

Os experimentos se concentram em modelos codificador-decodificador. Embora o artigo relate o uso de uma variante do ASK-LLM para reponderar o corpus de pré-treinamento do Gemma 3, não apresenta uma comparação experimental própria com arquiteturas apenas decodificadoras (_decoder-only_).

## Conclusão

O estudo compara seleção por qualidade e por cobertura no pré-treinamento de LLMs. A cobertura pode preservar o desempenho usando menos dados únicos, enquanto a avaliação contextual de qualidade com ASK-LLM pode superar o treinamento com todos os dados e acelerar a convergência. Nos cenários estudados, a curadoria por LLM melhora a relação entre quantidade de dados e qualidade do modelo; a vantagem econômica depende também do custo de seleção e de sua amortização.

## Apêndices: complementos e limitações

- **A — Impacto:** os autores esperam que o pré-treinamento eficiente reduza custos e emissões amortizadas, reconhecendo os riscos associados à maior acessibilidade dos LLMs.
- **B — Limitações:** os experimentos usam apenas o C4 e dois tamanhos de modelos T5. A generalização para outros conjuntos, escalas e arquiteturas requer investigação. Não há avaliação de programação, e os resultados dependem de ajuste fino posterior; portanto, não estabelecem o efeito da seleção sobre modelos pré-treinados utilizados diretamente com prompts zero-shot ou few-shot.
- **C — Algoritmos:** detalha a seleção top-k do ASK-LLM e o procedimento de duas passagens do DENSITY. Sob as hipóteses teóricas apresentadas, a seleção inversamente proporcional à densidade tende à uniformidade no espaço de representações. A implementação do estimador utiliza 80 MB de memória para pontuar 364 milhões de embeddings, além dos recursos necessários para obter e disponibilizar esses embeddings.
- **D — Técnicas comparadas:** descreve as implementações e os hiperparâmetros. O DENSITY usa embeddings de 768 dimensões do Sentence-T5-Base. Q-Classifier e DSIR usam Wikipédia e BookCorpus como fontes de referência de alta qualidade. O apêndice também ilustra as repetições adicionais dos subconjuntos menores para manter 524 bilhões de tokens processados.
- **E — Tamanho efetivo:** formaliza o ajuste das curvas de desempenho dos modelos T5 de referência e a mediana das estimativas de tamanho equivalente por tarefa.
- **F — Avaliação:** detalha perplexidade, perplexidade em fontes de alta qualidade, GLUE, SuperGLUE, CNN/DailyMail, SQuAD e as avaliações após ajuste no FLANv2, incluindo MMLU, BBH, raciocínio e perguntas e respostas. Há avaliações com exemplos no prompt após ajuste fino, o que é diferente de avaliar diretamente o modelo apenas pré-treinado.
- **G — Resultados adicionais:** reúne distribuições das pontuações, análises de afinidade por tópicos e resultados completos dos amostradores, modelos e taxas de seleção, complementando as comparações do texto principal.
- **H — Resultados qualitativos:** apresenta textos e percentis de qualidade atribuídos pelos avaliadores. Os exemplos ilustram como baixa perplexidade pode favorecer repetição e falta de contexto ou rejeitar conteúdo informativo sobre assuntos raros, além de mostrar diferenças de julgamento entre os tamanhos de LLM.
