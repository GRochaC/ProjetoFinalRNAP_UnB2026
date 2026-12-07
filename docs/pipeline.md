# Pipeline do projeto

O projeto compara **dois modos de escolher exemplos para anotação**, mantendo o restante do experimento igual.

A ideia aproveitada do artigo *How to Train Data-Efficient LLMs* é a seleção por **cobertura do conjunto de dados**. No projeto, essa ideia será investigada no treinamento supervisionado de um avaliador de linguagem simples, sob um orçamento limitado de anotações.

Referências locais: [resumo do artigo](resumo_HTTDE.md) e [definição do projeto](definicao.md).

```mermaid
flowchart TD
    A[Definir critérios e protocolo de anotação] --> B[Coletar e limpar textos governamentais]
    B --> C[Separar por documento: candidatos, validação e teste]
    C --> D[Conjunto de candidatos sem rótulos]
    C --> E[Anotar validação e teste comuns]
    D --> F[Selecionar B exemplos aleatórios]
    D --> G[Selecionar B exemplos por diversidade semântica]
    F --> H[Anotar os exemplos selecionados]
    G --> H
    H --> I[Treinar o mesmo modelo em cada subconjunto]
    E --> I
    I --> J[Comparar desempenho, variação e custo]
```

## 1. Transformar linguagem simples em uma tarefa de classificação

O recorte considera explicar termos técnicos, apresentar siglas e redigir frases em ordem direta. A referência normativa do projeto é a [Lei nº 15.263/2025](https://www2.camara.leg.br/legin/fed/lei/2025/lei-15263-14-novembro-2025-798293-publicacaooriginal-177011-pl.html).

A tarefa terá **três critérios**, em uma classificação multirrótulo: uma mesma definição pode apresentar vários problemas. Em cada critério, marcar **sim** quando houver pelo menos uma ocorrência do problema na entrada e **não** quando não houver.

| Entrada | Saídas possíveis |
|---|---|
| Definição de um serviço governamental | Termo técnico sem explicação: sim/não |
| Mesma definição | Sigla sem apresentação prévia: sim/não |
| Mesma definição | Presença de inversão da ordem direta: sim/não |

Os critérios estão descritos no [manual de anotação](manual_anotacao.md), em uma versão inicial para o piloto, com definições, exemplos positivos, exemplos negativos e regras para casos duvidosos. No terceiro critério, o recorte considera sujeito posposto e complemento verbal antecipado, com as exclusões descritas no manual; voz passiva, sujeito oculto e expressões no início da frase não caracterizam automaticamente o problema.

A **unidade de análise** será a definição de um serviço governamental, composta pelo título do serviço e pelo texto integral da seção **“O que é?”**, nessa ordem e com os parágrafos preservados. Esse também será o contexto disponível para avaliar os três critérios: uma explicação ou apresentação no título vale para o restante da entrada; conteúdo de outras seções da página não será considerado.

**Resultado da etapa:** tarefa definida, formato dos rótulos e manual de anotação.

## 2. Coletar e preparar o corpus

Reunir textos de páginas de serviços governamentais, procurando variedade de assuntos e órgãos.

Para cada exemplo, manter:

- Texto e contexto necessário.
- URL e data da coleta.
- Identificador da página ou documento de origem.
- Órgão e categoria do serviço, quando disponíveis.

Remover menus, rodapés, conteúdo vazio e duplicatas. Preservar títulos e estrutura quando ajudarem a interpretar o texto.

**Resultado da etapa:** um conjunto de candidatos ainda sem anotações.

## 3. Separar candidatos, validação e teste antes da seleção

Fazer a divisão aleatória por **documento de origem**, mantendo trechos da mesma página na mesma partição. Usar o corpus após a deduplicação por URL ou por título e definição iguais, com espaços normalizados. Definir as proporções e uma semente fixa e registrar a atribuição dos documentos às partições para permitir a reprodução da divisão.

**Limitação aceita:** não será realizada comparação ou agrupamento de páginas por similaridade textual. Textos quase duplicados de páginas diferentes poderão aparecer em partições distintas, causando possível vazamento e superestimação do desempenho. Essa limitação deverá ser registrada na apresentação e na interpretação dos resultados.

| Partição | Uso |
|---|---|
| Candidatos | Fonte dos exemplos que cada estratégia poderá selecionar |
| Validação | Escolha de configurações e limiares de classificação |
| Teste | Comparação final entre as estratégias |

Validação e teste devem ser comuns às duas estratégias e escolhidos independentemente delas. O teste deve representar a distribuição em que se pretende usar o avaliador.

**Resultado da etapa:** partições fixas e reproduzíveis, sem compartilhar a mesma página entre partições, com possível vazamento entre páginas de conteúdo semelhante.

## 4. Fazer um piloto de anotação

Antes do experimento principal, anotar uma pequena amostra para verificar:

- Se os critérios são compreensíveis.
- Se existem exemplos suficientes com e sem cada problema.
- Quanto tempo cada anotação exige.
- Quais casos geram dúvidas.

Se houver um segundo anotador, usar parte dessa amostra para medir concordância e revisar o manual. Se o trabalho for realizado por um único anotador, registrar essa limitação e revisar uma parcela das anotações em outro momento.

Depois, congelar o protocolo. Exemplos usados para desenvolver o manual não devem integrar o teste final.

**Resultado da etapa:** protocolo validado e estimativa realista do orçamento.

## 5. Implementar as duas estratégias de seleção

Definir um orçamento B: a quantidade de exemplos de treinamento que cada estratégia receberá.

**Escolha registrada em 7 de dezembro de 2026:** B = **50 exemplos por estratégia e por repetição**, conforme decisão de Guilherme. Para a execução inicial com três repetições, isso corresponde a até 300 exemplos únicos de treinamento; sobreposições entre seleções permitem reutilizar anotações. As anotações de piloto, validação e teste têm orçamento separado. As sementes definidas são **67, 42 e 69**, uma por repetição.

**Modelo de embeddings:** `intfloat/multilingual-e5-small`, revisão fixa `614241f622f53c4eeff9890bdc4f31cfecc418b3`, com 384 dimensões, normalização L2 e execução em CPU. A entrada é `query: ` seguida do título, dois saltos de linha e definição integral. O prefixo segue a orientação dos autores para agrupamento. Os embeddings foram calculados uma única vez e reutilizados nas três repetições, sem ajuste dos pesos do modelo.

O script [gerar_embeddings.py](../scripts/gerar_embeddings.py) registra o hash do arquivo de candidatos, IDs, comprimentos e versões das bibliotecas. A auditoria de 7 de dezembro de 2026 encontrou **124 dos 4.939 candidatos acima do limite de 512 tokens**, incluindo prefixo e tokens especiais. Conforme decisão de Guilherme, essas entradas são divididas em blocos contíguos de tokens, sem sobreposição ou truncamento, com o prefixo `query: ` em cada bloco e o título apenas no início da entrada. Os vetores dos blocos são normalizados com L2, combinados pela média ponderada pela quantidade de tokens de conteúdo (excluindo prefixo e tokens especiais) e normalizados novamente. São **5.063 blocos**, combinados em um vetor por candidato. A saída desse procedimento está em `data/embeddings/blocos_v1/`; a auditoria inicial foi preservada em `data/embeddings/`.

**Seleção aleatória:** sortear B exemplos sem reposição do conjunto de candidatos.

**Seleção por diversidade semântica:** gerar embeddings dos candidatos com um modelo fixo e selecionar exemplos que cubram diferentes regiões desse espaço.

Uma implementação inicial possível é:

1. Gerar e normalizar os embeddings.
2. Agrupar os candidatos em B clusters.
3. Selecionar, em cada cluster, o exemplo mais próximo do centro.

Isso produz B representantes de grupos semanticamente diferentes. É uma **adaptação da ideia de cobertura**, não uma reprodução do DENSITY do artigo. Para reproduzir esse método especificamente, será necessário implementar sua estimativa de densidade e a amostragem inversamente proporcional a ela.

**Implementação:** [selecionar_exemplos.py](../scripts/selecionar_exemplos.py) ordena os candidatos por ID antes das seleções. Para cada semente, usa `random.Random(semente).sample` sem reposição e KMeans com `n_clusters=50`, `n_init=10`, inicialização `k-means++`, algoritmo `lloyd`, `max_iter=300` e `tol=0.0001`. O representante é o membro do próprio cluster com menor distância euclidiana ao centro; empates exatos favorecem o menor ID. Os metadados registram sementes, hashes, versões, tempos e sobreposições. A união para anotação é embaralhada com semente 42 e exportada sem indicação da estratégia.

A seleção deve usar apenas os textos e seus embeddings, sem consultar os rótulos.

**Resultado da etapa:** dois subconjuntos com a mesma quantidade de exemplos.

**Execução de 7 de dezembro de 2026:** foram gerados 4.939 vetores de 384 dimensões e seis seleções de 50 exemplos (duas por semente). A união contém **241 serviços únicos**, considerando sobreposições entre estratégias e repetições. Na mesma repetição, houve um exemplo comum entre as estratégias na semente 67 e nenhum nas sementes 42 e 69. Os subconjuntos e seus metadados estão em `data/selecoes/`; `uniao_para_anotar.jsonl` é a entrada sem indicação de estratégia para a próxima etapa. As saídas parciais das execuções interrompidas foram preservadas separadamente e não alimentaram a seleção.

## 6. Anotar os subconjuntos e treinar o avaliador

Anotar a união dos exemplos selecionados. Se um exemplo aparecer nas duas estratégias, sua anotação pode ser reutilizada. Para reduzir viés, o anotador deve receber os textos sem indicação da estratégia que os selecionou.

Treinar um classificador neural multirrótulo, usando um modelo pré-treinado apropriado para português, com uma saída binária por critério.

**Preparação em 7 de dezembro de 2026:** anotações de treinamento (241 serviços),
validação (200) e teste (200) concluídas, conforme os relatórios de anotação. O
script `scripts/preparar_treinamento.py` montou as seis seleções rotuladas de 50
serviços e a validação comum em `data/treinamento/preparado_v1/`.

**Modelo aceito por Guilherme:** BERTimbau Base
(`neuralmind/bert-base-portuguese-cased`), revisão
`94d69c95f98f7d5b2a8700c420230ae10def0baa`. Configuração em
`configs/bertimbau_base_v1.json`. A auditoria com seu tokenizer encontrou cinco
entradas longas na validação; por semente 67, 42 e 69, são respectivamente 2, 1 e 0
nas seleções aleatórias e 6, 5 e 6 nas seleções por diversidade. Todas cabem em até
dois blocos de 512 tokens. O texto será dividido sem descarte nem sobreposição,
com 510 tokens de conteúdo por bloco e dois especiais. As representações `[CLS]`
serão combinadas por média ponderada pelo número de tokens de conteúdo antes da
camada de classificação; a perda será por serviço. Essa aproximação não permite
atenção entre blocos e pode separar evidências relacionadas. A execução do
BERTimbau completo será feita no Colab, conforme a implementação descrita abaixo.
O teste não foi acessado pela auditoria de tokenização.

**Implementação do treinamento preparada em 7 de dezembro de 2026:**
`scripts/treinar_avaliador.py`, com configuração fixa em
`configs/treinamento_colab_v1.json`, e notebook `notebooks/treinar_colab.ipynb`.
O notebook executa um ensaio separado e depois seis ajustes independentes no
Colab; as sementes de treinamento são 67, 42 e 69, iguais dentro de cada par.
O checkpoint usa a perda de validação, com parada após quatro épocas sem
melhora mínima, até 20 épocas. Os limiares são ajustados na validação somente
após escolher o checkpoint, com regra comum às duas estratégias. Os detalhes
de arquitetura, hiperparâmetros, retomada e exportação estão no README e nas
configurações. Os testes locais usam um BERT mínimo aleatório; o BERTimbau completo
ainda precisa do ensaio em GPU. Não há treinamentos experimentais concluídos
nem resultados de teste nesta implementação.

Nas duas condições, manter iguais:

- Modelo inicial e arquitetura.
- Pré-processamento e limite de entrada.
- Configurações de treinamento e regra de parada.
- Procedimento de escolha dos limiares na validação.

Assim, a diferença experimental será o conjunto selecionado.

**Resultado da etapa:** um avaliador treinado com dados aleatórios e outro com dados selecionados por diversidade.

## 7. Avaliar no mesmo teste e repetir o experimento

Usar **macro-F1 entre os critérios** como métrica principal e apresentar também precisão, revocação e F1 de cada critério. Isso permite verificar se o ganho está concentrado em apenas um tipo de problema.

A comparação principal será:

$$
\Delta F1 = F1_{\text{diversidade}} - F1_{\text{aleatório}}.
$$

Repetir a seleção e o treinamento com diferentes sementes, usando as mesmas sementes de treinamento nas comparações correspondentes. Relatar média, dispersão e, quando viável, intervalo de confiança da diferença.

Também registrar tempo de anotação e custo de seleção. **Igualar a quantidade de exemplos não garante igual esforço humano**, pois alguns textos podem ser mais demorados de avaliar.

**Resultado da etapa:** evidência sobre desempenho, estabilidade e custo de cada estratégia.

## 8. Interpretar os resultados e responder à pergunta

Além das métricas, examinar se a seleção por diversidade:

- Cobriu mais assuntos e órgãos.
- Reduziu redundância entre os exemplos.
- Encontrou mais exemplos de problemas raros.
- Favoreceu diversidade temática sem melhorar a identificação dos problemas.

Esse último resultado também seria relevante: diversidade de assunto pode não corresponder à diversidade dos fenômenos linguísticos que se deseja detectar.

## Escopo inicial e orçamento

Para uma primeira versão executável, começar com **três critérios, um orçamento fixo, duas estratégias e pelo menos três repetições**. Depois, se houver tempo de anotação, acrescentar outros orçamentos para construir uma curva de desempenho versus quantidade de dados.

O orçamento de treinamento deve ser distinguido das anotações de validação, teste e piloto. Ao repetir seleções, também pode ser necessário anotar novos exemplos; esse custo total precisa entrar no planejamento.
