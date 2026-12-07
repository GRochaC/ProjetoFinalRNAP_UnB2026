# Relatório do piloto de anotação

Rodada realizada em 6 de dezembro de 2026 por **agente_ia**, seguindo o manual **0.1** e a etapa 4 do pipeline. Foram examinados os 20 exemplos do sorteio existente, na ordem registrada, sem executar o preparador nem modificar amostra, sorteio, corpus ou partições. O título foi lido antes da definição integral, com seus parágrafos preservados. Apenas esses textos foram usados para decidir os critérios; órgão, URLs e outras seções não forneceram explicações ou expansões de siglas.

Esta é uma anotação por IA, **não uma validação por anotadores humanos**. O usuário resolveu as dúvidas terminológicas de 783 (insumos como palavra genérica) e 1947 (comunidade externa como expressão geral), ratificou as classificações das demais dúvidas e confirmou a origem dos trechos de 4833 e 5332. Após essa confirmação, o agente classificou 5332. Essa revisão assistida não equivale a anotação humana independente ou reanotação cega, não mede concordância humana e não estima orçamento ou esforço humano. O manual permanece na versão inicial 0.1; esta rodada não congela o protocolo nem realiza seleção de treinamento ou treinamento de modelos.

## Contagens

| Critério | Positivos (1) | Negativos (0) | Pendentes no critério (null) | Total |
|---|---:|---:|---:|---:|
| Termo técnico sem explicação | 11 | 9 | 0 | 20 |
| Sigla sem apresentação prévia | 16 | 4 | 0 | 20 |
| Inversão da ordem direta | 6 | 14 | 0 | 20 |

Há **20 exemplos concluídos e nenhum pendente**. Todos os critérios estão decididos, sem campos `null`. Os exemplos 783 e 1947 receberam T=0 por decisão do usuário; as suspeitas de extração de 4833 e 5332 foram encerradas pelas confirmações do usuário. Em 4833 foram mantidos os três positivos; em 5332 a análise da entrada integral resultou em três negativos. Nenhum texto foi corrigido ou completado.

Nos 20 exemplos concluídos, há respectivamente **11/9**, **16/4** e **6/14** positivos/negativos nos três critérios. As contagens são descritivas desta amostra, não estimativas de frequência no corpus. Ausência observada de positivos em um subconjunto ou de algum subtipo nesta amostra não demonstra ausência do fenômeno no corpus. Nesta rodada, os positivos sintáticos se sustentam em sujeitos pospostos; não foi identificada evidência inequívoca de complemento verbal antecipado como fundamento adicional.

## Resultado por exemplo e decisões

T = termo técnico; S = sigla; I = inversão. As evidências literais, justificativas e reordenações estão em `anotacoes.jsonl`; a tabela resume a análise, inclusive dos negativos.

| ID | T | S | I | Situação e decisão principal |
|---|---:|---:|---:|---|
| 998 | 1 | 1 | 0 | Fundos Estruturados não recebe explicação; CVM não é apresentada. Infinitivos não constituem inversão. A brevidade e a falta de ponto final, isoladamente, não comprovam corte. |
| 228 | 1 | 1 | 0 | Pessoa jurídica delimita o público sem explicação. LGPD e ANPD já ocorrem no título. Petição de titular e controlador recebem esclarecimentos no corpo; sujeito oracional em É importante frisar fica excluído. |
| 2445 | 0 | 1 | 0 | Certificação de conclusão do ensino médio tem objeto acessível no contexto; ENEM e IFRR não são apresentados. Possibilita não introduz sujeito nominal posposto identificado; a infinitiva não fundamenta inversão pelo recorte. |
| 2179 | 1 | 1 | 1 | Representante legal não é explicado; Ibama e Siscomex não têm expansão. PCA e NA estão apresentados no título, RFB junto à ocorrência. O recolhimento de taxas é sujeito nominal posposto em Não é necessário, e não sujeito oracional. |
| 1987 | 1 | 0 | 0 | Transferência de embriões é explicada, mas manejo de receptoras não. Não há siglas; passiva com um embrião antes de é transferido não inverte a ordem. |
| 1249 | 0 | 1 | 0 | Não tomar vocabulário pedagógico formal, por si só, como termo técnico necessário e sem explicação. DNIT aparece no título antes do nome do departamento. Sem inversão abrangida. |
| 921 | 0 | 0 | 0 | O nome do certificado explicita o documento e acompanha CRAF. Visa atualizar tem sujeito implícito; no Certificado é expressão de localização, não complemento verbal antecipado que fundamente o rótulo. |
| 4833 | 1 | 1 | 1 | Extração confirmada pelo usuário; exemplo concluído. Benefícios tributários não são explicados; siglas no título não são apresentadas. Será cobrada a TCIF tem sujeito posposto. Mantidos os positivos sobre a entrada recebida. |
| 783 | 0 | 1 | 0 | Dúvida resolvida pelo usuário: insumos é palavra genérica neste contexto; exemplo concluído. Coronavírus não é nome completo de COVID-19. Imperativo Acesse e relativas não fundamentam inversão. |
| 5224 | 0 | 1 | 0 | Graduação e processo seletivo são usados em sentido educacional corrente, sem outra especialização identificada. UFRJ não é expandida. Condição inicial e intercalação após aprovado não invertem sujeito e locução. |
| 3742 | 1 | 1 | 1 | Classes de anticorpos não são explicadas pelo esclarecimento geral da finalidade dos exames. BKV e outras siglas já ocorrem sem expansão no título. São realizados testes sorológicos apresenta sujeito posposto. |
| 288 | 1 | 1 | 1 | A definição esclarece STFC, mas não outorga; Anatel não é apresentada. O sujeito composto com os serviços local e de longa distância vem após São modalidades. |
| 272 | 1 | 1 | 1 | Atribuições regimentais limita os assuntos sem explicação. ANS já ocorre no título. Audiência vem após poderá ser concedida; a reordenação mantém a passiva. |
| 841 | 1 | 1 | 0 | Certificação metrológica não é explicada. MRC e PMRC são apresentados, CETEM e A2LA não. O fragmento nominal com particípios não constitui oração com sujeito posposto. |
| 1947 | 0 | 0 | 0 | Dúvida resolvida pelo usuário: comunidade externa é expressão geral neste contexto; exemplo concluído. Não há siglas. Trata-se de não tem sujeito expresso posposto; fragmento do título não fundamenta inversão. |
| 2069 | 0 | 1 | 0 | Não inferir termo técnico apenas das siglas ou dos nomes de entidades; o corpo descreve o registro de materiais. PNLD e FNDE não são apresentados. Segmento com quais analisado como interrogativa indireta, conforme exclusão. |
| 4477 | 1 | 1 | 1 | Poderes legais de representação não são explicados; Serpro não é apresentado. CBS recebe apresentação no título. A participação vem após será admitida. |
| 5332 | 0 | 0 | 0 | Usuário confirmou o parágrafo na seção O que é?, apenas com o texto existente. O gerenciamento é descrito pelas atividades que abrange; não foi identificado termo técnico necessário sem explicação. Não há siglas; Consiste tem sujeito implícito e o segundo parágrafo é fragmento nominal. Exemplo concluído. |
| 244 | 1 | 1 | 0 | Licitações não é explicado; ANS não é expandida, RPS é apresentado. Em É fornecida o sujeito é implícito, não posposto. |
| 4968 | 0 | 1 | 0 | Categorias educacionais e registro são descritos sem outra especialização identificada; UFPB não é apresentada. Sujeitos expressos vêm antes dos verbos e o imperativo não fundamenta inversão. |

As decisões terminológicas negativas não formam lista de palavras automaticamente permitidas: dependem do contexto e do público do manual. Em uma futura anotação humana independente, convém examinar também essa fronteira, inclusive nos exemplos 1249, 5224 e 4968.

## Integridade da extração

Não foi identificada ausência completa de título ou definição. A comparação com a amostra confirma a fidelidade às entradas armazenadas, mas não prova a completude em relação ao HTML original. Não foram consultadas páginas externas para completar ou verificar conteúdo.

- **4833 — suspeita encerrada pelo usuário:** confirmado que o bloco de custos pertence à seção O que é? e que a entrada está completa. O percentual foi preservado tal como recebido, sem inventar sua base. Não houve correção nem exclusão; os três positivos foram mantidos e o status passou a concluída.
- **5332 — suspeita encerrada pelo usuário:** confirmado que o segundo parágrafo está na seção O que é?, apenas com o conteúdo existente. O agente avaliou integralmente essa entrada, sem acrescentar conteúdo, e decidiu 0 nos três critérios. A aparência de etapa/documentação não indica mistura de seções neste caso.
- **1987 — redação anômala:** útero de égua uma receptora é erro interno de redação possível, sem evidência suficiente de mistura ou corte. Não foi corrigido nem contado como inversão sintática do recorte.
- **4968 — remissão resolvida nesta rodada:** siga as orientações abaixo encerra uma frase completa e pode remeter a outra seção; isoladamente não comprova que a definição foi cortada. A remissão não autoriza incorporar orientações ausentes.

As confirmações de origem foram fornecidas pelo usuário nesta conversa; o agente não realizou nova consulta ao HTML. Não restam impedimentos de extração registrados. Se houver futura mudança de texto, reavaliar os três critérios, preservando a rastreabilidade. Nesta rodada não houve correção de fontes nem exclusão de exemplos.

## Dúvidas e revisão humana

Todas as dúvidas estão preservadas nas fichas como histórico, inclusive as que não impediam um positivo já sustentado por outra ocorrência. O usuário ratificou a classificação do agente nas demais dúvidas; as decisões foram mantidas e receberam esse registro de revisão. Isso confirma os rótulos dos exemplos sem estabelecer novas regras gerais para cada expressão ambígua. Não houve consulta linguística ou terminológica externa; portanto, não há fontes externas ou decisões baseadas em consultas a documentar nesta rodada.

| ID | Dúvida | Decisão nesta rodada / ação humana |
|---|---|---|
| 783 | Insumos é especializado e necessário ou palavra genérica suficientemente contextualizada? | Resolvida pelo usuário: palavra genérica neste contexto. T=0, evidências vazias e status concluída; não houve consulta à lista externa. |
| 1947 | Comunidade externa é categoria administrativa técnica ou expressão geral? | Resolvida pelo usuário: expressão geral neste contexto. T=0, evidências vazias e status concluída. |
| 228 | Operador está explicado e é necessário ao entendimento do público? | Classificação ratificada pelo usuário. Pessoa jurídica já sustenta T=1. |
| 2445 | certenemifrr é nome alternativo, código ou acrônimo? | Classificação ratificada pelo usuário. Não usar como evidência nesta rodada; ENEM/IFRR já sustentam S=1. |
| 2179 | N.A. retoma NA do título ou está associado de modo incompatível a Produtos de Controle Ambiental? | Classificação ratificada pelo usuário. Ibama/Siscomex já sustentam S=1. |
| 1987 | Produtos tem significado zootécnico acessível pela referência anterior a potro? | Classificação ratificada pelo usuário. Manejo de receptoras já sustenta T=1. |
| 3742 | Nome em português apresenta adequadamente siglas estrangeiras como ELISA e PCR? | Classificação ratificada pelo usuário. Siglas anteriores no título já sustentam S=1. |
| 841 | ISO em ISO 17034:2016 é sigla autônoma ou parte de código? | Classificação ratificada pelo usuário. Aplicada exclusão ao identificador completo; alcance aceito nesta revisão. CETEM/A2LA já sustentam S=1. |
| 2069 | Segmento para quais etapas de ensino constitui antecipação computável? | Classificação ratificada pelo usuário. Aplicada exclusão de construção interrogativa; análise aceita nesta revisão. |
| 4477 | Associação posterior de CBS a Reforma Tributária do Consumo desfaz apresentação inicial? | Classificação ratificada pelo usuário. Não: título apresenta Contribuição sobre Bens e Serviços junto de CBS; registrar imprecisão posterior. |
| 244 | Produtos no sentido regulatório fica suficientemente esclarecido por estados de operação? | Classificação ratificada pelo usuário. Licitações já sustenta T=1; a dúvida sobre produtos permanece apenas como histórico da análise. |

As duas suspeitas de extração (4833 e 5332) também foram encerradas, conforme a seção anterior. Não restam dúvidas ou impedimentos registrados com resolução pendente nesta rodada. A confirmação do usuário e a releitura do agente não são anotação independente nem concordância entre anotadores. A revisão independente do protocolo continua sendo uma etapa metodológica futura, e não um status pendente das fichas.

## Sugestões concretas para revisão do manual

Estas são propostas para discussão, não alterações aplicadas à versão 0.1:

1. Acrescentar pares contrastivos para insumos, comunidade externa, manejo e categorias educacionais, explicitando quando há significado especializado necessário e quando o contexto basta. Usar as decisões do usuário para 783 (palavra genérica) e 1947 (expressão geral) como exemplos contextuais negativos, sem transformá-las em exclusões automáticas. Incluir um caso em que uma sigla não explicada não implica automaticamente T=1.
2. Acrescentar casos com explicação contextual parcial: operador versus controlador, produtos zootécnicos e produtos regulatórios. Indicar como avaliar a necessidade de compreender cada termo para o serviço.
3. Exemplificar variantes pontuadas, plurais e nomes aglutinados de siglas, expansões estrangeiras e identificadores de normas: NA/N.A., ALCs, certenemifrr, EIE/ELISA, PCR e ISO 17034:2016. Distinguir primeira apresentação de associações imprecisas posteriores.
4. Contrastar É necessário apresentar o documento (sujeito oracional excluído) com Não é necessário o recolhimento de taxas (sujeito nominal posposto). Acrescentar verbo de ligação com sujeito composto posposto, interrogativa indireta e particípio em fragmento nominal. Manter reordenações na mesma voz.
5. Definir triagem explícita para suspeita versus falha confirmada de extração, incluindo custos ou etapas dentro da definição, remissões a abaixo e frases curtas sem ponto final. Registrar quem audita o limite da seção e como preservar versões antes de corrigir.
6. Explicitar a relação entre campo decidido e exemplo bloqueado por extração, com um exemplo de positivos provisórios e status pendente. Padronizar o registro de dúvidas com critério, trecho, questão, decisão e impedimento.
7. Planejar anotação humana independente de uma parcela que inclua positivos, negativos e pendentes, seguida de discussão documentada. Com uma única pessoa, fazer reanotação posterior sem acesso às respostas anteriores; isso não substitui concordância entre pessoas.

## Tempos, orçamento e verificações

`tempo_segundos` ficou **null nos 20 exemplos**: não houve cronometragem individual confiável da leitura, decisão e revisão. Nenhum tempo foi estimado ou inventado. Mesmo tempos medidos de um agente não estimariam esforço humano de anotação. Estimar orçamento humano exige medir pessoas executando o procedimento, incluindo revisão e resolução de dúvidas.

A verificação automatizada confirmou JSONL válido com 20 registros na ordem original; mesmos IDs, documentos, títulos, definições e parágrafos; correspondência com `amostra.jsonl` e `sorteio.json`; rótulos restritos a 0/1/null; identificação agente_ia e manual 0.1; listas vazias para negativos; evidência literal e justificativa para todo positivo; elementos sintáticos e ordem_direta nos positivos de inversão; e consistência de status e dúvidas. As reordenações também foram relidas para conferir sentido e voz verbal.

Hashes SHA-256 anteriores e posteriores confirmaram a preservação dos demais arquivos preexistentes em data, docs, scripts e tests, incluindo amostra, sorteio, fontes e partições. O hash de candidatos coincide com o registrado no sorteio. Apenas as fichas foram alteradas e este relatório foi criado; não foi executado o preparador. A revisão formal não demonstra que todos os julgamentos linguísticos estejam corretos: eles continuam sujeitos à revisão humana indicada acima.

Na atualização das duas decisões do usuário, foram novamente conferidos os 20 registros, a preservação dos textos e dos demais campos, os rótulos, as evidências e as contagens. As dúvidas anteriores foram preservadas nas fichas como histórico, junto da decisão e de sua atribuição ao usuário. Naquela atualização, apenas os exemplos 783 e 1947 mudaram de rótulo e status; os demais arquivos de dados permaneceram idênticos por SHA-256.

Na atualização final, as confirmações do usuário encerraram as suspeitas de extração de 4833 e 5332. Os dois status passaram a concluída; em 5332 os três rótulos passaram de null a 0 após análise pelo agente, preservando evidências vazias. A ratificação das demais classificações foi registrada nas dúvidas históricas. Os 20 registros, as contagens e a preservação dos arquivos de origem foram novamente verificados.
