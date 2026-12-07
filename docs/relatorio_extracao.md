# Relatório de extração e análise exploratória

## Coleta

A coleta reuniu definições de serviços governamentais do gov.br em 6 de dezembro de 2026. A duração total informada foi de **3 horas, 12 minutos e 36 segundos**. Os registros foram coletados entre **00:45:18 e 03:57:46**, no fuso `America/Sao_Paulo` (UTC−03:00); esses horários correspondem ao primeiro e ao último serviço salvo, não ao início e ao término do processo.

O crawler implementado em [scrapper.py](../scripts/scrapper.py) parte da listagem de órgãos em `https://www.gov.br/pt-br/servicos`, visita cada órgão e percorre suas páginas de serviços. Nos dois níveis, a paginação avança pelo parâmetro `b_start:int`, em incrementos de 30, até não encontrar links novos. Links repetidos são ignorados dentro de cada listagem de órgãos ou de serviços de um órgão.

De cada serviço, extrai o título principal, excluindo `span.nomes-populares`, e o conteúdo integral da seção **“O que é?”**. Remove quebras de formatação do HTML, substitui quebras de linha no título por espaços, elimina tabulações no título e preserva os parágrafos da definição. As demais seções da página não integram o texto analisado.

As configurações usadas estão em [config.py](../scripts/config.py): coleta sem limite de órgãos ou páginas, pausa de 1 segundo antes de cada tentativa, timeout de 5 segundos por operação de rede e até duas novas tentativas após uma falha, totalizando no máximo três tentativas por requisição. Os serviços são gravados em lotes de 50 no arquivo [servicos.jsonl](../data/brutos/servicos.jsonl), com salvamento do lote final incompleto. O cronômetro informa o tempo decorrido a cada 5 segundos e a duração total ao terminar.

## Metadados

Cada linha do JSONL contém um serviço com os seguintes campos:

| Campo | Conteúdo |
|---|---|
| `id` | Inteiro sequencial atribuído nesta execução; não é um identificador permanente entre coletas. |
| `nome_servico` | Título principal do serviço. |
| `o_que_e` | Definição integral, com os parágrafos preservados. |
| `url` | Endereço da página do serviço. |
| `orgao` | Nome extraído do título da página do órgão; na ausência dele, utiliza o identificador da URL. |
| `url_orgao` | Endereço do órgão de origem. |
| `data_coleta` | Data e hora de obtenção do HTML, em ISO 8601, com indicação do fuso. |

A categoria temática não foi coletada nesta versão. O corpus ainda não contém rótulos de anotação.

## Resultados da análise

O método `analisar_servicos`, em [analise_exploratoria.py](../scripts/analise_exploratoria.py), valida os campos obrigatórios e procura duplicatas por URL ou pelo par título e definição, normalizando espaços na comparação textual. Mantém a primeira ocorrência e informa as exclusões no terminal. A comparação de URLs desconsidera fragmentos e barras finais. Textos apenas semelhantes não são identificados por esse procedimento.

O arquivo original é preservado, e a versão deduplicada é salva em [servicos_sem_duplicatas.jsonl](../data/processados/servicos_sem_duplicatas.jsonl).

| Indicador | Resultado |
|---|---:|
| Serviços coletados | 5.339 |
| Serviços após deduplicação | 5.339 |
| Duplicatas removidas | 0 |
| Órgãos representados no corpus | 238 |
| Tamanho médio dos textos | 653,44 caracteres |
| Desvio padrão populacional dos tamanhos | 516,68 caracteres |
| Mediana dos tamanhos | 483 caracteres |
| Menor / maior texto | 66 / 3.110 caracteres |

O tamanho corresponde a `len(nome_servico + "\n\n" + o_que_e)`, incluindo espaços e quebras de parágrafo. As estatísticas globais acima foram calculadas sobre os serviços individuais, sem fazer uma média das médias dos órgãos.

O arquivo [analise.jsonl](../data/processados/analise.jsonl) contém uma linha por órgão, com `orgao`, `quantidade_servicos`, `tamanho_medio_texto_caracteres`, `desvio_padrao_texto_caracteres` e `proporcao`. A proporção é a quantidade de serviços do órgão dividida pelo total deduplicado, expressa entre 0 e 1.

Os cinco órgãos com mais serviços representam **20,43%** do corpus:

| Órgão | Serviços | Proporção | Média de caracteres | Desvio padrão |
|---|---:|---:|---:|---:|
| Secretaria Especial da Receita Federal do Brasil (RFB) | 334 | 6,26% | 895,52 | 489,51 |
| Fundação Oswaldo Cruz (FIOCRUZ) | 214 | 4,01% | 726,76 | 470,54 |
| Ministério da Saúde (MS) | 192 | 3,60% | 580,79 | 345,50 |
| Agência Nacional de Vigilância Sanitária (ANVISA) | 186 | 3,48% | 461,41 | 262,01 |
| Ministério da Ciência, Tecnologia e Inovação (MCTI) | 165 | 3,09% | 753,55 | 531,49 |

## Falhas e limitações do registro

| Ocorrência | Quantidade nesta coleta |
|---|---|
| Novas tentativas de requisição (retries) | Não disponível |
| Falhas definitivas em serviços ou órgãos | Não disponível |
| Órgãos sem serviços encontrados | Não disponível |
| Total de órgãos visitados | Não disponível |

Essas contagens não podem ser recuperadas dos JSONLs: o crawler exibe mensagens apenas no terminal, e o histórico da execução não foi salvo. Portanto, a ausência desses números não significa que houve zero falhas. Os 238 órgãos contabilizados são os que possuem serviços no arquivo final.

O código permite retries em erros de rede, timeout e erros HTTP; também pode descartar serviços por falhas de decodificação ou ausência de título ou definição. Esses são motivos previstos na implementação, sem comprovação de sua frequência nesta execução. Uma listagem válida sem links novos encerra a paginação e não constitui, por si só, uma falha. A ausência do contêiner esperado, por outro lado, é tratada como erro e não comprova que o órgão não possui serviços.

Para quantificar essas ocorrências em futuras coletas, será necessário persistir os logs ou um resumo de execução em arquivo.
