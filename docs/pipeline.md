# Pipeline do projeto

O projeto compara **dois modos de escolher exemplos para anotação**, mantendo o restante do experimento igual.

A ideia aproveitada do artigo *How to Train Data-Efficient LLMs* é a seleção por **cobertura do conjunto de dados**. No projeto, essa ideia será investigada no treinamento supervisionado de um avaliador de linguagem simples, sob um orçamento limitado de anotações.

Referências locais: [resumo do artigo](resumo_HTTDE.md) e [definição do projeto](definicao.md).

**Situação atual — atualização de 7 de dezembro de 2026:** treinamento (etapa 6)
e avaliação no teste (etapa 7) concluídos, com os retornos conferidos localmente. O
ZIP leve com as seis execuções foi recebido em `data/retorno_colab/` e aprovado
na conferência de integridade, configurações, fontes, históricos, limiares e
métricas recalculadas. Detalhes no [relatório do retorno](relatorio_retorno_colab.md).
O ZIP de teste contém as seis avaliações em CPU nos mesmos 200 serviços, com
1.200 previsões conferidas. O macro-F1 médio foi **0,6227 para aleatório e
0,6550 para diversidade**, diferença de **+0,0322**. A interpretação dos
resultados (etapa 8) foi consolidada no escopo básico acordado, com exemplos
ilustrativos, custos disponíveis e limitações, no
[relatório de interpretação](interpretacao_resultados.md). A sexta execução de treinamento
(diversidade, semente 69) sofreu uma falha na renomeação de `ultimo.pt.tmp` para
`ultimo.pt` no Drive. O script `scripts/recuperar_execucao_colab.py` retomou do
checkpoint da época 14 no disco local do Colab, executou as épocas 15 e 16 e
copiou os resultados finais para o Drive com verificação. A saída confirmou
“Recuperação concluída e conferida no Drive” e código de saída 0.
Anteriormente, o autor informou **2 h 24 min** na diversidade da semente 42;
esse tempo parcial não representa o tempo final do experimento. A parte 7 do
notebook corresponde aos treinamentos da **etapa 6 deste pipeline**; a etapa 7 do
pipeline, de avaliação no teste, já foi concluída em CPU.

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

Os critérios estão descritos no [manual de anotação](manual_anotacao.md), versão **0.2 congelada em 7 de dezembro de 2026**, com definições, exemplos positivos, exemplos negativos e regras para casos duvidosos. No terceiro critério, o recorte considera sujeito posposto e complemento verbal antecipado, com as exclusões descritas no manual; voz passiva, sujeito oculto e expressões no início da frase não caracterizam automaticamente o problema.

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

**Escolha registrada em 7 de dezembro de 2026:** B = **50 exemplos por estratégia e por repetição**, conforme decisão do autor. Para a execução inicial com três repetições, isso corresponde a até 300 exemplos únicos de treinamento; sobreposições entre seleções permitem reutilizar anotações. As anotações de piloto, validação e teste têm orçamento separado. As sementes definidas são **67, 42 e 69**, uma por repetição.

**Modelo de embeddings:** `intfloat/multilingual-e5-small`, revisão fixa `614241f622f53c4eeff9890bdc4f31cfecc418b3`, com 384 dimensões, normalização L2 e execução em CPU. A entrada é `query: ` seguida do título, dois saltos de linha e definição integral. O prefixo segue a orientação dos autores para agrupamento. Os embeddings foram calculados uma única vez e reutilizados nas três repetições, sem ajuste dos pesos do modelo.

O script [gerar_embeddings.py](../scripts/gerar_embeddings.py) registra o hash do arquivo de candidatos, IDs, comprimentos e versões das bibliotecas. A auditoria de 7 de dezembro de 2026 encontrou **124 dos 4.939 candidatos acima do limite de 512 tokens**, incluindo prefixo e tokens especiais. Conforme decisão do autor, essas entradas são divididas em blocos contíguos de tokens, sem sobreposição ou truncamento, com o prefixo `query: ` em cada bloco e o título apenas no início da entrada. Os vetores dos blocos são normalizados com L2, combinados pela média ponderada pela quantidade de tokens de conteúdo (excluindo prefixo e tokens especiais) e normalizados novamente. São **5.063 blocos**, combinados em um vetor por candidato. A saída desse procedimento está em `data/embeddings/blocos_v1/`; a auditoria inicial foi preservada em `data/embeddings/`.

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
Os rótulos das três partições foram produzidos por IA, com adjudicações humanas
documentadas nos [relatórios de treinamento](relatorio_anotacao_treinamento.md) e
[avaliação](relatorio_anotacao_avaliacao.md). Não constituem anotação humana
independente nem permitem estimar o custo humano completo de anotação.

**Modelo aceito pelo autor:** BERTimbau Base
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
configurações. Os testes locais usam um BERT mínimo aleatório. A execução no
Colab já alcançou os treinamentos principais, conforme o relato do autor;
os artefatos leves das seis execuções principais já foram recebidos e conferidos
localmente. Os checkpoints físicos continuam no Drive e não integram o ZIP leve.
Os resultados de teste foram posteriormente recebidos e conferidos, conforme a etapa 7.

**Progresso informado no Colab:** a célula alcançou diversidade, semente 69, sexta
execução na ordem do notebook. As cinco anteriores retornaram sem erro nessa
passagem. Os seis marcadores de conclusão e as previsões foram posteriormente
conferidos no retorno leve; os pesos físicos não foram baixados.
A última execução foi recuperada e concluída na época 16, conforme o log enviado.
O checkpoint escolhido foi o da época 12; a escolha pela perda de validação e
os limiares foram conferidos nos arquivos exportados.
A falha observada foi `FileNotFoundError` na renomeação do temporário no Drive;
o log não estabelece por que esse arquivo deixou de estar disponível. Os
2 h 24 min parciais anteriores não representam o tempo total do experimento.

**Conferência concluída:** `scripts/verificar_retorno_colab.py` aprovou o ZIP
`resultados_colab_20261207T205410631592Z.zip`, com 43 arquivos e seis execuções,
sem faltantes. A comparação com os dados e código locais passou. As escolhas de
checkpoint, paradas, limiares e métricas foram recalculadas e conferidas. O
macro-F1 médio ajustado na validação é **0,6887 para aleatório e 0,6965 para
diversidade**, diferença média de **+0,0078**. Essas métricas são de ajuste na
validação, não substituem a comparação final no teste. O JSON detalhado está em
`data/retorno_colab/verificacao_resultados.json`.

**Encaminhamento concluído:** os seis melhores checkpoints preservados no Drive
foram avaliados no teste em CPU, com os limiares já fixados, sem baixar os modelos
para o projeto local. Os tempos registrados no treinamento incluem validação e salvamento, com diferenças de
I/O e recuperação local; não representam exclusivamente cálculo do treinamento.

**Melhoria para futuras execuções:** o notebook de treinamento agora utiliza o
pacote `dist/rnap_colab_v2.zip`, o ponto de entrada `scripts/treinar_colab_seguro.py`
e a persistência em `scripts/persistir_checkpoints.py`. Os checkpoints são escritos
atomicamente no disco local; ao fim de cada época, uma geração nova é copiada e
conferida por hash no Drive, com manifesto escrito por último e sem rename remoto.
São retidos dois snapshots durante o treino e um depois da publicação final
conferida. A retomada usa a geração íntegra mais recente, com alternativa anterior
se necessário. Após três falhas de sincronização, o progresso local é preservado
e a execução é interrompida para correção. O novo fluxo usa a pasta
`RNAP_trabalho2/bertimbau_v2`, preservando a série v1 e a avaliação atual.
O loop e os hiperparâmetros do experimento concluído não foram modificados.

O notebook e o [relatório da etapa 6](relatorio_retorno_colab.md) avisam para
conferir a cota real da conta e reservar pelo menos **25 GB livres no Drive**
para uma nova série, além dos arquivos já existentes, e 8 GB no disco local.
Os snapshots, resultados e exportações de modelos são arquivos grandes;
falhas e itens na lixeira podem aumentar o consumo. A melhoria foi testada
localmente com BERT mínimo e falhas simuladas; não implica novo treinamento
ou substituição dos resultados já obtidos.

Nas duas condições, manter iguais:

- Modelo inicial e arquitetura.
- Pré-processamento e limite de entrada.
- Configurações de treinamento e regra de parada.
- Procedimento de escolha dos limiares na validação.

Assim, a diferença experimental será o conjunto selecionado.

**Resultado da etapa:** um avaliador treinado com dados aleatórios e outro com dados selecionados por diversidade.

## 7. Avaliar no mesmo teste e repetir o experimento

**Preparação implementada em 7 de dezembro de 2026:**
`scripts/preparar_teste.py` conferiu os 200 serviços anotados, a correspondência
dos textos com a partição congelada e a ausência de sobreposição por ID, URL e
texto exato normalizado com candidatos e validação. Também conferiu os IDs das
entradas preparadas de treino/validação. A entrada e os hashes estão em
`data/avaliacao/preparado_v1/`; isso não é uma avaliação dos modelos no teste.

`scripts/avaliar_teste.py` audita as seis execuções antes da inferência, reutiliza
o modelo e o processamento do treinamento e aplica os limiares salvos, sem
ajuste no teste. Exporta previsões por ID, métricas por execução/critério e
diferenças pareadas por semente, com média e desvio padrão amostral. Com três
pares, a análise é descritiva, sem intervalo de confiança. O notebook separado
`notebooks/avaliar_teste_colab.ipynb` e o pacote gerado por
`scripts/empacotar_teste_colab.py` permitem usar os checkpoints diretamente no
Drive, depois de encerrar e conferir a etapa 6. O fluxo foi verificado com
dados artificiais e um BERT mínimo e depois executado com os checkpoints reais
no Colab. Os pesos físicos permanecem no Drive; o retorno com as previsões e
métricas finais já foi recebido e conferido localmente.

**Alternativa após o limite de GPU no Colab:** o notebook de avaliação usa CPU
por padrão (`USAR_GPU = False`, acelerador de hardware **Nenhum**) e salva em
`RNAP_trabalho2/teste_cpu_v1/`. Os seis checkpoints continuam no Drive; não é
necessário refazer treinamentos nem baixar os pesos. A mesma arquitetura,
tokenização e os limiares fixados são preservados. O protocolo registra o
dispositivo; podem ocorrer pequenas diferenças numéricas em relação à GPU.

**Execução e conferência concluídas em 7 de dezembro de 2026:** o arquivo
`data/retorno_colab/resultados_teste_20261207T214833575891Z.zip` contém 16 arquivos,
seis execuções e 200 previsões por execução, todas em CPU. Foram conferidos o
CRC, a ausência de arquivos extras ou duplicados, os hashes do manifesto, o
código de avaliação e a entrada de teste contra os arquivos locais. Os IDs e
rótulos das 1.200 previsões correspondem ao mesmo teste; probabilidades e
predições estão consistentes com os limiares fixados na validação.
As épocas, os contratos, os limiares e os hashes declarados dos checkpoints
correspondem ao retorno de treinamento. Os pesos físicos não foram incluídos
no ZIP nem conferidos localmente. As métricas por critério, o CSV e as diferenças
pareadas foram recalculados e aprovados. O registro detalhado está em
[verificacao_teste.json](../data/retorno_colab/verificacao_teste.json).

| Semente | Macro-F1 aleatório | Macro-F1 diversidade | Diferença (diversidade − aleatório) |
|---|---:|---:|---:|
| 67 | 0,6470 | 0,6237 | −0,0233 |
| 42 | 0,5779 | 0,6768 | +0,0989 |
| 69 | 0,6433 | 0,6643 | +0,0211 |
| **Média** | **0,6227** | **0,6550** | **+0,0322** |
| **Desvio padrão amostral** | **0,0389** | **0,0277** | **0,0618** |

A diversidade teve maior macro-F1 em duas das três sementes e ganho médio de
**3,22 pontos percentuais**. A diferença variou de −0,0233 a +0,0989; com apenas
três pares, a análise é descritiva, sem conclusão de significância estatística
ou intervalo de confiança. Checkpoints, limiares e hiperparâmetros não foram
reajustados no teste. As três repetições correspondem às seleções e aos
treinamentos já concluídos nas sementes 67, 42 e 69.

| Critério | F1 médio aleatório | F1 médio diversidade |
|---|---:|---:|
| Termo técnico sem explicação | 0,7154 | 0,7496 |
| Sigla sem apresentação prévia | 0,8342 | 0,8291 |
| Inversão da ordem direta | 0,3186 | 0,3862 |

O tempo somado dos seis loops de inferência foi **956,33 segundos** (cerca de
15 min 56 s), excluindo auditoria, carregamento, tokenização e exportação. Esse
valor não representa o tempo total da sessão. Cada execução registrou um
serviço de teste com dois blocos; os demais couberam em um bloco.

Usar **macro-F1 entre os critérios** como métrica principal e apresentar também precisão, revocação e F1 de cada critério. Isso permite verificar se o ganho está concentrado em apenas um tipo de problema.

A comparação principal será:

$$
\Delta F1 = F1_{\text{diversidade}} - F1_{\text{aleatório}}.
$$

Repetir a seleção e o treinamento com diferentes sementes, usando as mesmas sementes de treinamento nas comparações correspondentes. Relatar média, dispersão e, quando viável, intervalo de confiança da diferença.

Também registrar tempo de anotação e custo de seleção. **Igualar a quantidade de exemplos não garante igual esforço humano**, pois alguns textos podem ser mais demorados de avaliar.

**Resultado da etapa:** desempenho no teste e variação entre sementes
conferidos. O custo de seleção e os tempos disponíveis foram consolidados na
etapa 8, registrando que o custo humano completo de anotação não foi medido.

## 8. Interpretar os resultados e responder à pergunta

**Consolidada no escopo básico em 7 de dezembro de 2026:** o
[relatório de interpretação](interpretacao_resultados.md) reúne comparação
descritiva, resultados por critério, cinco exemplos discutidos, contagens dos
rótulos nos seis subconjuntos, custos registrados, limitações e conclusão.
Não foram feitos novos ajustes com base no teste. A diversidade apresentou
ganho médio de 3,22 pontos percentuais de macro-F1, com vantagem em duas das
três sementes, sem evidência de superioridade geral ou economia comprovada de
esforço humano. Permanecem as limitações de três repetições, rótulos de IA com
adjudicações humanas e possível similaridade entre páginas de partições distintas.

A revisão completa de construções sintáticas, cobertura temática e redundância
não foi realizada e fica como possibilidade de análise futura.

Em uma extensão da análise, examinar se a seleção por diversidade:

- Cobriu mais assuntos e órgãos.
- Reduziu redundância entre os exemplos.
- Encontrou mais exemplos de problemas raros.
- Favoreceu diversidade temática sem melhorar a identificação dos problemas.

Esse último resultado também seria relevante: diversidade de assunto pode não corresponder à diversidade dos fenômenos linguísticos que se deseja detectar.

## Escopo inicial e orçamento

Para uma primeira versão executável, começar com **três critérios, um orçamento fixo, duas estratégias e pelo menos três repetições**. Depois, se houver tempo de anotação, acrescentar outros orçamentos para construir uma curva de desempenho versus quantidade de dados.

O orçamento de treinamento deve ser distinguido das anotações de validação, teste e piloto. Ao repetir seleções, também pode ser necessário anotar novos exemplos; esse custo total precisa entrar no planejamento.
