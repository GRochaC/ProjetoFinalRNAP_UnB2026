# Relatório da anotação por IA dos exemplos de treinamento

Data: 7 de dezembro de 2026. Manual: versão 0.2 congelada. Autoria das 241 fichas: `agente_ia`.

## Origem e preservação

A única lista de exemplos utilizada foi `data/selecoes/uniao_para_anotar.jsonl`. A entrada contém exatamente **241 registros e 241 IDs únicos**, todos do tipo inteiro, e somente os campos `id`, `titulo` e `definicao`. O campo original `id` foi mapeado para `id_exemplo`, preservando valor e tipo. Títulos e definições foram copiados literalmente, com parágrafos, espaços e pontuação preservados, na mesma ordem da entrada.

Não existiam fichas no destino ao iniciar esta rodada. As fichas foram preparadas e o progresso foi salvo em dez lotes: nove de 25 exemplos e um de 16. Revisões feitas pelo próprio agente nesta rodada conservam sua autoria de IA; dúvidas resolvidas permanecem registradas nas fichas.

| Arquivo | SHA-256 |
|---|---|
| Entrada: `data/selecoes/uniao_para_anotar.jsonl` | `f5990b244d118054a9b73b5100a59233f5e8b9ea97bedab8f54e469f5336e25a` |
| Manual: `docs/manual_anotacao.md` | `b404c62891b67843fb544cd3b63a8bd0b60d9adb408f34fef3a50864053903bc` |
| Saída: `data/anotacoes/treinamento/anotacoes.jsonl` | `777005bccf1de08966ce2d859872edab04c7ce4c7b40e43e7db07d5ef477c344` |

Foram lidos o manual integral, o pipeline e o README. Para cada serviço, o título foi lido antes da definição integral e os três critérios foram avaliados separadamente. As decisões foram produzidas pela leitura e análise do agente; scripts serviram para preparar fichas, transcrever decisões, salvar lotes, verificar integridade e calcular contagens. Não foi utilizada classificação por palavras-chave, expressões regulares, previsões ou cópia de rótulos históricos.

Não foram consultados arquivos de seleção por estratégia, clusters, metadados da seleção, anotações históricas dos exemplos, validação ou teste. Os exemplos e decisões ilustrativos já contidos no manual foram lidos como parte do protocolo. Não houve consultas externas linguísticas, terminológicas ou a páginas atuais; todas as fontes de dúvidas ficaram em `null`. Nenhuma decisão foi atribuída ao usuário nesta rodada.

## Resultado

**241 examinadas, 233 concluídas e 8 pendentes de revisão.** Nenhuma ficha permanece em `nao_iniciada`.

| Critério | Positivos (1) | Negativos (0) | Nulos |
|---|---:|---:|---:|
| `termo_tecnico_sem_explicacao` | 141 | 97 | 3 |
| `sigla_sem_apresentacao_previa` | 174 | 65 | 2 |
| `inversao_ordem_direta` | 38 | 201 | 2 |

As contagens abrangem as 241 fichas, inclusive os critérios já decididos de fichas pendentes. Há sete rótulos nulos em sete fichas; a oitava pendência é de integridade da extração e bloqueia a ficha mesmo com três rótulos binários. Os rótulos dessa ficha são provisórios até a auditoria e a reavaliação dos critérios afetados.

Os 38 positivos sintáticos estão sustentados por sujeitos pospostos. Não foi identificado positivo inequívoco sustentado apenas por complemento verbal antecipado nesta amostra. Isso descreve esta rodada e seu recorte; **não demonstra ausência de complementos antecipados ou de qualquer fenômeno no corpus**. As frequências da união selecionada não estimam, por si sós, a distribuição do corpus.

## Pendências que exigem revisão humana

As oito fichas abaixo conservam `pendente_revisao`. As dúvidas estão detalhadas no JSONL, com critério, trecho literal, questão, impedimento, decisão, responsável e fonte. Os rótulos dos critérios impeditivos permanecem em `null`; a pendência de extração bloqueia a ficha integralmente.

| ID | Critério ou problema | Motivo e revisão necessária |
|---:|---|---|
| 2174 | Inversão | A enumeração após “Não são consideradas operações STS” começa por “às operações”. A análise inicial como sujeito posposto não foi mantida: rever se há sujeito nominal malformado, tópico ou sujeito elíptico, sem corrigir o texto. |
| 366 | Termo técnico | Decidir se “operação em determinado mercado” exige um significado regulatório especializado de mercado ou se o sentido corrente basta. |
| 3796 | Sigla | Determinar se TELELAB é acrônimo sujeito a expansão ou nome próprio de programa; a descrição da finalidade não resolve a distinção. |
| 4355 | Sigla | Determinar se SINAL, em “SINAL DESAPARECIDOS”, é acrônimo ou palavra comum integrante do nome. Caixa alta isoladamente não decide. |
| 1485 | Termo técnico | Rever se “comunidades remanescentes de quilombos” exige explicação da categoria histórico-jurídica para o público de referência. |
| 3683 | Extração | O título trata da habilitação de centros e equipes, e a definição trata de pacientes consultarem prontuário e lista de espera. Conferir a associação título–definição e o limite da seção no HTML da coleta. |
| 1962 | Termo técnico | Decidir se “treinamento tático”, no contexto pouco especificado de jovens talentos e equipes profissionais, requer significado especializado não explicado. |
| 2989 | Inversão | Em “onde localiza o estabelecimento”, falta “se”; há dúvida entre sujeito posposto de localizar-se e objeto de localizar com sujeito oculto. |

Os pendentes devem ser resolvidos e revalidados antes do treinamento. Não devem ser descartados para reduzir o orçamento, redistribuídos ou substituídos por outros serviços. Nenhuma exclusão, correção textual, redistribuição ou nova seleção foi feita.

## Dúvidas, decisões e integridade da extração

Foram registrados **14 itens de dúvida: 5 resolvidos, 8 abertos impeditivos e 1 aberto não impeditivo**. As cinco decisões são do próprio agente, sem ratificação humana presumida:

- **4029 — extração:** o aviso menciona MGI e ColaboraGov em um serviço destinado ao MDIC. A inconsistência foi preservada; o aviso integrado ao texto não demonstra, isoladamente, mistura de seções ou corte. Suspeita encerrada sem alteração textual.
- **892 — sintaxe:** após releitura, “como etapa constituinte” foi analisado como predicativo; os nomes seguintes pertencem à expressão, e a análise ou deliberação é retomada por sujeito elíptico. Ausência de sujeito nominal expresso posposto sustenta rótulo 0, conforme a exclusão do manual.
- **4477 — siglas:** o título apresenta corretamente CBS; a associação posterior a “Reforma Tributária do Consumo” é imprecisa e foi preservada, sem invalidar a primeira apresentação. Serpro sustenta independentemente o positivo.
- **4892 — siglas:** o título apresenta Fundo de Desenvolvimento da Amazônia (FDA), mas a definição associa FDA a Fundo de Investimento da Amazônia. A inconsistência posterior foi preservada, sem invalidar a apresentação inicial. SUDAM sustenta o positivo.
- **1907 — extração:** o fragmento “Para solicitar segunda via de diplomas de graduação” foi preservado. Brevidade e redação fragmentária não demonstram corte por si sós, conforme a triagem do manual; o objeto é identificável pelo título.

**3742 — dúvida aberta não impeditiva:** requer revisão dirigida da correspondência de “Ensaio Imunoenzimático (EIE/ELISA)” com ELISA. A dúvida foi conservada, sem presumir equivalência apenas por proximidade. BKV e outras siglas inequivocamente sem apresentação no título já sustentam o positivo; portanto a ficha está concluída. O ID 3742 é recomendado para revisão humana adicional desse ponto, sem constituir a nona ficha pendente.

**Problema de extração impeditivo:** apenas o ID 3683 permanece com suspeita de integridade não resolvida. Não foi auditado HTML nem confirmada falha de coleta. A origem deverá ser conferida antes da conclusão; uma página atual não deve substituir silenciosamente a versão coletada. Os demais registros curtos, remissões, custos, etapas e erros de redação foram avaliados sem tratá-los automaticamente como falhas de extração. Os casos 4833 e 5332 não receberam nova pendência apenas pelas características já contempladas no manual.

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

Não houve falha de literalidade na validação. Os positivos sintáticos e suas reordenações receberam releitura adicional pelo agente: a posição do sujeito, o sentido e a voz verbal foram examinados. A passagem de oração reduzida para forma finita em algumas reordenações explicita a mesma relação sintática. Ajustes de concordância na reordenação não alteram o texto original. Essa revisão resolveu 892 como negativo e deixou 2174 pendente. No ID 355, a evidência de sigla foi corrigida para CIOT, pois IPEF já está apresentado no título.

As verificações automáticas conferem estrutura e correspondência textual; não certificam a correção linguística de cada decisão. Não foram executados coleta, embeddings, seleção, alteração de partições ou treinamento. Manual congelado, origem, seleções e anotações históricas não foram modificados.

## Autoria e limites experimentais

**Os rótulos foram produzidos por IA. Esta rodada não mede concordância humana nem custo humano e não equivale a anotação humana independente.** A comparação posterior das estratégias deverá explicitar essa origem dos rótulos, bem como o possível viés compartilhado entre critérios interpretados pelo agente. Uma ratificação futura não deve substituir silenciosamente a autoria das fichas.

`tempo_segundos` permanece `null` em todos os exemplos. Não foi registrado campo separado de duração de processamento da IA, e nenhum tempo foi estimado como esforço humano.

A entrega cobre a rodada de anotação solicitada, com pendências documentadas. **A etapa 6 inteira não foi concluída:** o treinamento não foi executado, e as pendências precisam ser resolvidas antes dele.
