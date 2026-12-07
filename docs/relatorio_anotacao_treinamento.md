# Relatório da anotação por IA dos exemplos de treinamento

Data: 7 de dezembro de 2026. Manual: versão 0.2 congelada. Autoria das 241 fichas: `agente_ia`, com resolução de oito pendências por Guilherme em manifestação neste chat na mesma data. Essa resolução assistida não constitui anotação humana independente.

## Origem e preservação

A única lista de exemplos utilizada foi `data/selecoes/uniao_para_anotar.jsonl`. A entrada contém exatamente **241 registros e 241 IDs únicos**, todos do tipo inteiro, e somente os campos `id`, `titulo` e `definicao`. O campo original `id` foi mapeado para `id_exemplo`, preservando valor e tipo. Títulos e definições foram copiados literalmente, com parágrafos, espaços e pontuação preservados, na mesma ordem da entrada.

Não existiam fichas no destino ao iniciar esta rodada. As fichas foram preparadas e o progresso foi salvo em dez lotes: nove de 25 exemplos e um de 16. Revisões feitas pelo próprio agente nesta rodada conservam sua autoria de IA; dúvidas resolvidas permanecem registradas nas fichas.

| Arquivo | SHA-256 |
|---|---|
| Entrada: `data/selecoes/uniao_para_anotar.jsonl` | `f5990b244d118054a9b73b5100a59233f5e8b9ea97bedab8f54e469f5336e25a` |
| Manual: `docs/manual_anotacao.md` | `b404c62891b67843fb544cd3b63a8bd0b60d9adb408f34fef3a50864053903bc` |
| Saída: `data/anotacoes/treinamento/anotacoes.jsonl` | `a6a0de3d0fd54f87c96ea7baa1867c79839c01f49dbfd9d64b56daee3c24772d` |

Foram lidos o manual integral, o pipeline e o README. Para cada serviço, o título foi lido antes da definição integral e os três critérios foram avaliados separadamente. As decisões foram produzidas pela leitura e análise do agente; scripts serviram para preparar fichas, transcrever decisões, salvar lotes, verificar integridade e calcular contagens. Não foi utilizada classificação por palavras-chave, expressões regulares, previsões ou cópia de rótulos históricos.

Não foram consultados arquivos de seleção por estratégia, clusters, metadados da seleção, anotações históricas dos exemplos, validação ou teste. Os exemplos e decisões ilustrativos já contidos no manual foram lidos como parte do protocolo. Na rodada inicial não houve consultas externas linguísticas, terminológicas ou a páginas atuais. Posteriormente, Guilherme resolveu as oito pendências em resposta explícita neste chat. As fontes dessas oito decisões registram a data, o item e sua resposta literal; as demais fontes permanecem em `null`.

## Resultado

**241 examinadas, 241 concluídas e nenhuma pendência impeditiva**, após as decisões de Guilherme. Nenhuma ficha permanece em `nao_iniciada`.

| Critério | Positivos (1) | Negativos (0) | Nulos |
|---|---:|---:|---:|
| `termo_tecnico_sem_explicacao` | 142 | 99 | 0 |
| `sigla_sem_apresentacao_previa` | 174 | 67 | 0 |
| `inversao_ordem_direta` | 40 | 201 | 0 |

As contagens abrangem as 241 fichas concluídas. Não há rótulos nulos. No ID 3683, a confirmação de origem feita por Guilherme encerrou a suspeita de extração; os três critérios foram reavaliados pelo agente sobre os textos confirmados e os valores 1/0/0 foram mantidos.

Os 40 positivos sintáticos estão sustentados por sujeitos pospostos. Não foi identificado positivo inequívoco sustentado apenas por complemento verbal antecipado nesta amostra. Isso descreve esta rodada e seu recorte; **não demonstra ausência de complementos antecipados ou de qualquer fenômeno no corpus**. As frequências da união selecionada não estimam, por si sós, a distribuição do corpus.

## Resolução humana das oito pendências

Guilherme respondeu aos oito itens apresentados neste chat em 7 de dezembro de 2026. As respostas foram transcritas no campo `fonte`, com atribuição em `responsavel_decisao: Guilherme`. As questões originais foram preservadas; `impede_conclusao: true` registra o impedimento original, encerrado pelo preenchimento de `decisao`. A autoria das fichas permanece `agente_ia` e o tempo humano não foi medido.

| ID | Critério ou problema | Resposta literal de Guilherme | Resultado |
|---:|---|---|---|
| 2174 | Inversão | “reconhecer sujeito posposto” | Rótulo 1, com evidência e reordenação na voz passiva. |
| 366 | Termo técnico | “basta para entender o serviço” | Rótulo 0. |
| 3796 | Sigla | “nome próprio” | TELELAB tratado como nome próprio; rótulo 0. |
| 4355 | Sigla | “nome do serviço” | SINAL tratado como nome do serviço; rótulo 0. |
| 1485 | Termo técnico | “identifica suficientemente” | Rótulo 0. |
| 3683 | Extração | “sim” | Confirmação de que título e definição pertenciam à mesma página e seção na coleta; suspeita encerrada e rótulos 1/0/0 mantidos após reavaliação. |
| 1962 | Termo técnico | “exige uma atividade especializada” | Rótulo 1 por atividade especializada central ao serviço sem explicação. |
| 2989 | Inversão | “posposto” | Rótulo 1 por sujeito posposto; reordenação explicita o “se” omitido na leitura adotada. |

Não houve correção textual, exclusão, substituição, redistribuição ou nova seleção. As decisões resolvem os casos locais sob o manual 0.2, que permanece congelado. Nenhum conteúdo explicativo externo foi incorporado às entradas.

O estado anterior, com 233 fichas concluídas e oito pendentes, foi preservado em `data/anotacoes/treinamento/historico/2026-12-07_antes_resolucao_usuario/anotacoes.jsonl` (SHA-256 `777005bccf1de08966ce2d859872edab04c7ce4c7b40e43e7db07d5ef477c344`), acompanhado da versão anterior deste relatório. Essa cópia é histórico e não deve alimentar o treinamento no lugar do arquivo atual.

## Dúvidas, decisões e integridade da extração

Foram registrados **14 itens de dúvida: 13 resolvidos (5 pelo agente e 8 por Guilherme), nenhum aberto impeditivo e 1 aberto não impeditivo**. As cinco decisões iniciais do próprio agente são:

- **4029 — extração:** o aviso menciona MGI e ColaboraGov em um serviço destinado ao MDIC. A inconsistência foi preservada; o aviso integrado ao texto não demonstra, isoladamente, mistura de seções ou corte. Suspeita encerrada sem alteração textual.
- **892 — sintaxe:** após releitura, “como etapa constituinte” foi analisado como predicativo; os nomes seguintes pertencem à expressão, e a análise ou deliberação é retomada por sujeito elíptico. Ausência de sujeito nominal expresso posposto sustenta rótulo 0, conforme a exclusão do manual.
- **4477 — siglas:** o título apresenta corretamente CBS; a associação posterior a “Reforma Tributária do Consumo” é imprecisa e foi preservada, sem invalidar a primeira apresentação. Serpro sustenta independentemente o positivo.
- **4892 — siglas:** o título apresenta Fundo de Desenvolvimento da Amazônia (FDA), mas a definição associa FDA a Fundo de Investimento da Amazônia. A inconsistência posterior foi preservada, sem invalidar a apresentação inicial. SUDAM sustenta o positivo.
- **1907 — extração:** o fragmento “Para solicitar segunda via de diplomas de graduação” foi preservado. Brevidade e redação fragmentária não demonstram corte por si sós, conforme a triagem do manual; o objeto é identificável pelo título.

**3742 — dúvida aberta não impeditiva:** requer revisão dirigida da correspondência de “Ensaio Imunoenzimático (EIE/ELISA)” com ELISA. A dúvida foi conservada, sem presumir equivalência apenas por proximidade. BKV e outras siglas inequivocamente sem apresentação no título já sustentam o positivo; portanto a ficha está concluída. O ID 3742 é recomendado para revisão humana adicional desse ponto, sem impedir a conclusão de nenhuma ficha. Guilherme não se manifestou sobre essa dúvida, que permanece aberta.

**Extração:** não resta suspeita impeditiva. No ID 3683, Guilherme confirmou a associação título–definição e sua origem na seção “O que é?” da coleta. A confirmação humana, com data e resposta literal, está registrada na ficha. O agente não auditou o HTML nem consultou página atual; não se atribui ao usuário um procedimento de conferência específico que ele não descreveu. A divergência de conteúdo foi mantida como característica da entrada confirmada. Os casos 4833 e 5332 não receberam nova pendência apenas pelas características já contempladas no manual.

## Verificações executadas

Foi criado `scripts/verificar_anotacoes_treinamento.py`. Comando reproduzível, a partir da raiz do projeto:

```bash
python3 -m scripts.verificar_anotacoes_treinamento
```

A execução passou e verificou:

- JSONL válido, sem linhas vazias, com exatamente 241 fichas e ausência de IDs duplicados.
- Hash da entrada; igualdade dos IDs, de seus tipos, da ordem e de todos os títulos e definições, incluindo parágrafos.
- Rótulos estritamente inteiros 0 ou 1, ou `null`; autoria `agente_ia`, versão 0.2 e `tempo_segundos: null` em todas as fichas.
- Chaves de critérios, esquema das dúvidas, texto literal das dúvidas, responsável das decisões resolvidas e coerência entre rótulos, impedimentos e status.
- Evidência e justificativa não vazias para cada positivo, `ordem_direta` para cada positivo sintático e evidências vazias para negativos e nulos.
- Ocorrência literal de cada trecho de evidência no título ou na definição da própria ficha.

Não houve falha de literalidade na validação. Os positivos sintáticos e suas reordenações receberam releitura adicional pelo agente: a posição do sujeito, o sentido e a voz verbal foram examinados. A passagem de oração reduzida para forma finita em algumas reordenações explicita a mesma relação sintática. Ajustes de concordância na reordenação não alteram o texto original. Na rodada inicial, essa revisão resolveu 892 como negativo e deixou 2174 pendente; Guilherme posteriormente reconheceu o sujeito posposto em 2174, que recebeu rótulo 1. No ID 355, a evidência de sigla foi corrigida para CIOT, pois IPEF já está apresentado no título.

Após registrar as oito decisões, o verificador foi executado novamente com sucesso: 241 fichas concluídas, zero nulos e zero pendências impeditivas. Uma comparação com a cópia anterior também confirmou que somente as oito fichas envolvidas foram alteradas e que textos, IDs, ordem, autoria, versão e tempos foram preservados.

As verificações automáticas conferem estrutura e correspondência textual; não certificam a correção linguística de cada decisão. Não foram executados coleta, embeddings, seleção, alteração de partições ou treinamento. Manual congelado, origem, seleções e anotações históricas não foram modificados.

## Autoria e limites experimentais

**Os rótulos foram produzidos por IA. Esta rodada não mede concordância humana nem custo humano e não equivale a anotação humana independente.** A comparação posterior das estratégias deverá explicitar essa origem dos rótulos, bem como o possível viés compartilhado entre critérios interpretados pelo agente. Uma ratificação futura não deve substituir silenciosamente a autoria das fichas.

`tempo_segundos` permanece `null` em todos os exemplos. Não foi registrado campo separado de duração de processamento da IA, e nenhum tempo foi estimado como esforço humano.

A rodada de anotação dos 241 serviços está concluída, com as oito pendências resolvidas por manifestação de Guilherme e uma dúvida não impeditiva preservada. **A etapa 6 inteira não foi concluída:** o treinamento não foi executado.
