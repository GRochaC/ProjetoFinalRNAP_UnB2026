# Manual de anotação de definições de serviços governamentais

**Versão 0.2 — congelada em 7 de dezembro de 2026, após leitura e concordância de Guilherme.**

Esta revisão incorpora os casos discutidos no [relatório do piloto](relatorio_piloto.md). A [versão 0.1 foi preservada](manual_anotacao_v0.1.md), pois as 20 fichas existentes foram anotadas com ela. Atualizar o manual não atualiza nem revalida automaticamente essas fichas. A revisão humana e sua conferência assistida estão documentadas ao final deste documento e no relatório posterior. O congelamento fixa as regras para treinamento, validação e teste; não reclassifica automaticamente as fichas históricas.

Este manual orienta a anotação de três características em definições de serviços governamentais: termo técnico sem explicação, sigla sem apresentação prévia e presença de inversão da ordem direta. Os rótulos serão usados para treinar e avaliar o classificador multirrótulo descrito no [pipeline do projeto](pipeline.md).

As regras abaixo são decisões operacionais do experimento, fixadas após o piloto. Alterações posteriores exigem justificativa, nova versão e revisão das anotações afetadas. A anotação não constitui uma avaliação completa da qualidade do texto nem uma certificação de conformidade com a legislação.

## Unidade de análise e contexto

Cada exemplo corresponde a **uma definição de serviço**, formada por:

1. Título do serviço.
2. Texto integral da seção **“O que é?”**.

Ler nessa ordem. Preservar parágrafos, subtítulos internos, listas e pontuação. Os três critérios consideram todo esse conteúdo; no critério sintático, avaliar apenas as construções abrangidas pela seção correspondente.

Não considerar menus, rodapés, outras seções, páginas vinculadas ou conhecimento sobre versões anteriores da página. Se uma sigla tiver sido apresentada apenas fora da entrada, ela continua sem apresentação para esta tarefa. Links não substituem explicações: considerar seu texto visível, sem abrir o destino para completar o contexto.

Uma definição com vários parágrafos continua sendo um único exemplo. Se o título ou a definição estiver ausente, o texto estiver cortado ou houver conteúdo misturado de outras seções, registrar **problema de extração** e corrigir ou excluir o exemplo antes da anotação final. Não atribuir “não” por falta de conteúdo.

O anotador e o modelo devem receber a mesma entrada textual completa. Se o texto exceder o limite de entrada do modelo, resolver isso na preparação do corpus; não truncar silenciosamente uma definição já anotada.

### Triagem de extração

Uma frase curta, falta de ponto final, erro de redação, remissão a “abaixo” ou presença de custos e etapas não comprovam, isoladamente, falha de extração. Se esse conteúdo pertence à seção “O que é?”, ele integra a entrada, mesmo que pareça inadequado à finalidade da seção. Não corrigir a redação para facilitar a classificação.

Quando houver suspeita que impeça confiar na integridade da entrada, registrar o trecho e a razão, mantendo `status: pendente_revisao`. O responsável pela auditoria deve conferir o limite da seção no HTML da coleta, quando disponível. Uma página atual pode ter mudado: registrar a fonte, a data da verificação, quem verificou e eventuais diferenças, sem substituir silenciosamente o texto coletado. A auditoria da extração é separada da decisão dos rótulos e não autoriza incorporar explicações de outras seções.

Se a entrada estiver correta, encerrar a suspeita com justificativa. Se houver falha confirmada, preservar a versão original e registrar a correção ou exclusão e seu responsável. Após qualquer correção textual, reavaliar os três critérios. Os casos 4833 e 5332 do piloto já tiveram a origem confirmada pelo usuário; não exigem nova auditoria apenas por terem motivado esta regra.

## Público de referência e significado dos rótulos

Considerar um **cidadão adulto leitor de português, sem formação especializada no assunto do serviço**. Mesmo serviços dirigidos a profissionais serão avaliados segundo esse público de referência, para manter uma regra comum. A familiaridade pessoal do anotador com um órgão ou uma área não deve determinar a resposta.

| Rótulo | Campo no conjunto de dados | Sim ou 1 | Não ou 0 |
|---|---|---|---|
| Termo técnico sem explicação | `termo_tecnico_sem_explicacao` | Há pelo menos um termo que atende à regra e não foi explicado. | Não há ocorrência que atenda à regra. |
| Sigla sem apresentação prévia | `sigla_sem_apresentacao_previa` | Há pelo menos uma sigla sem apresentação adequada na primeira ocorrência. | Todas foram apresentadas ou não há siglas. |
| Presença de inversão da ordem direta | `inversao_ordem_direta` | Há pelo menos uma inversão abrangida pelo recorte sintático. | Não há inversão abrangida pelo recorte. |

Os rótulos são independentes: um exemplo pode receber zero, um, dois ou três valores positivos. “Não” significa ausência da característica definida neste manual, sem implicar que o texto seja simples em todos os aspectos.

Uma ocorrência inequívoca basta para “sim”. Para “não”, verificar toda a entrada. Registrar pelo menos uma evidência literal e uma justificativa para cada rótulo positivo; não é necessário contar todas as ocorrências.

## Termo técnico sem explicação

### Definição e decisão

Termo técnico é uma palavra ou expressão com significado especializado em uma área, como direito, saúde, previdência ou administração pública. Para marcar **sim**, devem ocorrer simultaneamente três condições:

1. A expressão tem uso especializado no contexto do serviço.
2. Entender seu significado é necessário para compreender o serviço, seu objeto, público ou condições descritas na entrada.
3. A entrada não fornece uma explicação acessível desse significado.

Uma palavra longa, formal ou pouco frequente não é automaticamente técnica. Nomes próprios de órgãos e programas também não são termos técnicos apenas por serem desconhecidos. Se houver dúvida sobre a natureza especializada de uma expressão, registrar a dúvida para revisão.

Uma explicação adequada pode ser uma definição, uma paráfrase ou um exemplo que esclareça o significado no contexto. Repetir o termo, indicar apenas uma lei ou substituí-lo por outro termo igualmente especializado não basta. A explicação pode aparecer **antes ou depois** da expressão, inclusive em outro parágrafo da entrada, desde que a relação seja clara.

### Exemplos

Os exemplos deste manual são fictícios e ilustram apenas o critério indicado, salvo no exemplo completo ao final.

| Texto | Rótulo | Justificativa |
|---|---|---|
| “O serviço permite solicitar a outorga para uso da água.” | Sim | “Outorga” tem significado especializado necessário para entender o serviço e não é explicado. |
| “O serviço permite solicitar a outorga, uma autorização para usar água de rios ou outras fontes.” | Não | A expressão recebe uma explicação acessível. |
| “O serviço permite solicitar uma autorização para usar água de rios.” | Não | Não há termo técnico sem explicação neste exemplo. |
| “O serviço permite solicitar a outorga, conforme a legislação vigente.” | Sim | A referência à legislação não explica o termo. |

### Casos duvidosos e relação com siglas

Não marcar este critério apenas porque existe uma sigla sem expansão: isso pertence ao segundo rótulo. Se o nome por extenso também contiver um termo técnico não explicado, avaliar esse termo separadamente. Apresentar o nome completo de uma sigla não garante que seu significado esteja acessível.

Durante o piloto, manter um registro compartilhado de expressões discutidas, com contexto, decisão e justificativa. Esse registro não deve funcionar como uma lista automática de palavras proibidas: uma mesma expressão pode estar explicada em um exemplo e não em outro.

### Contexto e explicações parciais

Avaliar cada expressão separadamente. Uma explicação de “controlador” não explica automaticamente “operador”; descrever a transferência de embriões não explica automaticamente o manejo das receptoras. Uma descrição pode esclarecer uma atividade sem usar uma definição formal, desde que permita ao público de referência entender o significado necessário naquele contexto. Informar apenas a finalidade de um exame não explica necessariamente suas classes ou métodos.

Palavras como “produtos”, “insumos”, “graduação” e “comunidade externa” não têm um rótulo fixo. Perguntar qual significado é exigido naquela entrada e que informação textual permite compreendê-lo. Se a distinção especializada não for necessária para entender o serviço, não marcar apenas por existir um uso técnico possível. Se for necessária e não estiver esclarecida, aplicar as três condições do critério; se isso não puder ser decidido, registrar a dúvida.

Os pares abaixo são fictícios e exemplificam decisões operacionais desta revisão, examinadas na revisão do protocolo:

| Texto | Rótulo neste critério | Justificativa |
|---|---|---|
| “Consulte a lista de insumos, como máscaras e luvas, disponíveis para compra.” | Não | Os exemplos esclarecem o sentido necessário de insumos. |
| “Solicite autorização para importar insumos farmacêuticos ativos.” | Sim | A categoria especializada delimita o objeto da autorização sem explicação. |
| “O curso é aberto à comunidade externa, isto é, pessoas sem vínculo com a universidade.” | Não | O público é explicado na entrada. |
| “O serviço orienta o manejo de receptoras em programas de transferência de embriões.” | Sim | A menção ao programa não esclarece a atividade especializada de manejo de receptoras. |
| “O curso de graduação é a formação superior que permite obter o primeiro diploma universitário.” | Não | O significado educacional está explicitado. |
| “Envie seu pedido pelo sistema XYZ.” | Não | Uma sigla sem apresentação não basta para identificar outro termo técnico sem explicação. O critério de siglas é positivo. |

No piloto, “insumos” (783) e “comunidade externa” (1947) foram considerados expressões gerais pelo usuário nos respectivos contextos. Essas decisões não são exclusões automáticas para novas entradas. As expressões dos exemplos 1249, 5224 e 4968 também devem ser examinadas na revisão humana da fronteira entre uso corrente e especializado.

## Sigla sem apresentação prévia

### Definição e decisão

Considerar siglas e acrônimos formados a partir de nomes ou expressões, independentemente de serem lidos letra por letra ou como uma palavra. A grafia pode conter letras minúsculas, como em “Capes”. Não tratar toda palavra em maiúsculas como sigla.

Marcar **sim** quando pelo menos uma sigla aparecer pela primeira vez sem o nome completo **antes dela ou junto dessa ocorrência**. São apresentações aceitas:

- “Certidão Negativa de Débitos (CND)”.
- “CND (Certidão Negativa de Débitos)”.
- Nome completo seguido da sigla com travessão, vírgula ou outra ligação textual inequívoca.
- Nome completo no título e sigla correspondente na definição, quando a correspondência for clara.

Não exigir proximidade imediata se o nome completo já tiver aparecido e a associação for inequívoca. Depois da apresentação, a sigla pode aparecer sozinha.

### Exemplos

| Texto | Rótulo | Justificativa |
|---|---|---|
| “O serviço permite emitir a CND.” | Sim | A sigla não foi apresentada. |
| “O serviço permite emitir a Certidão Negativa de Débitos (CND).” | Não | A apresentação ocorre junto da primeira menção. |
| “O serviço permite emitir a CND (Certidão Negativa de Débitos).” | Não | O nome completo acompanha a primeira ocorrência. |
| “A CND pode ser solicitada aqui. CND significa Certidão Negativa de Débitos.” | Sim | A explicação posterior não acompanha a primeira ocorrência. |
| “Informe o CPF para solicitar o serviço.” | Sim | Não há exceção por familiaridade com a sigla. |

### Regras para casos especiais

- **Siglas conhecidas:** não abrir exceções para CPF, INSS ou outras siglas consideradas populares.
- **Sigla no título:** sua primeira ocorrência é a do título. Expandir apenas depois, no corpo da definição, não corrige essa ocorrência.
- **Várias siglas:** apresentar uma não compensa a ausência de apresentação de outra.
- **Expansão incompleta ou incompatível:** não aceitar como apresentação adequada. Se a correspondência não puder ser decidida, registrar para revisão.
- **Abreviações e unidades:** formas como “art.”, “nº” e “kg” ficam fora deste rótulo.
- **Endereços e códigos:** não procurar siglas dentro de URLs, endereços de e-mail ou códigos de identificação. Uma sigla usada como palavra no texto de um link continua sendo avaliada.

### Variantes e correspondência do nome completo

- **Pontuação e plural:** tratar “NA” e “N.A.” como variantes apenas quando o contexto indicar o mesmo referente. Um “s” de plural, como em “ALCs”, não cria uma nova sigla quando a relação com a forma apresentada for clara. A semelhança gráfica não resolve uma associação incompatível com o nome completo.
- **Nomes aglutinados:** formas como “certenemifrr” não devem ser decompostas automaticamente em siglas. Verificar se a entrada as emprega como acrônimo de uma expressão ou como nome/código. Se a distinção afetar o rótulo e não houver base suficiente, deixar o critério pendente.
- **Siglas estrangeiras:** o nome completo no idioma de origem ou uma tradução acessível pode apresentar a sigla, desde que a entrada associe inequivocamente esse nome à ocorrência. Não exigir que as iniciais da tradução coincidam com as letras da sigla. Uma descrição genérica da finalidade não substitui o nome completo. Nos casos ambíguos, como as associações de EIE/ELISA e PCR discutidas no piloto, registrar a correspondência proposta e revisá-la; não presumir equivalência apenas por proximidade.
- **Identificadores de normas:** em “ISO 17034:2016”, aplicar a exclusão ao identificador completo, como foi aceito para 841 no piloto. Em “A ISO publicou a norma”, a forma é usada como nome de entidade e deve ser avaliada como sigla autônoma.
- **Imprecisão posterior:** uma associação incorreta posterior não apaga uma primeira apresentação adequada, como no caso de CBS em 4477. Registrar a inconsistência nas dúvidas. Se a primeira apresentação já for incompleta ou incompatível, ela não atende à regra.

Essas orientações de correspondência, especialmente para traduções, nomes aglutinados e códigos, integram a versão 0.2 aceita por Guilherme. Uma dúvida local não impede um positivo sustentado por outra sigla inequivocamente sem apresentação na mesma entrada.

## Presença de inversão da ordem direta

### Definição e recorte sintático

A referência é a sequência **sujeito → verbo → complementos**. Sujeito é o elemento sobre o qual se declara algo e com o qual o verbo normalmente concorda; ele não corresponde necessariamente a quem pratica uma ação. Na frase “A certidão é emitida pelo órgão”, o sujeito é “a certidão”.

Neste experimento, marcar **sim** quando uma oração declarativa apresentar:

1. **Sujeito expresso depois do verbo ou da locução verbal**, em vez de antes; ou
2. **Complemento verbal antecipado**, alterando a sequência sujeito → verbo → complemento. Não incluir aqui a colocação regular de pronomes átonos, como “me”, “se” e “lhe”.

Verificar essas relações dentro de cada oração, inclusive em períodos com mais de uma oração. Não comparar o sujeito de uma oração com o verbo de outra. Tratar uma locução como “pode emitir” como um conjunto verbal.

O recorte não inclui todo afastamento possível da ordem direta descrito por gramáticas ou guias. **O deslocamento isolado de expressões de tempo, lugar, modo ou condição não basta para marcar “sim”**, se a sequência de sujeito, verbo e complementos permanecer preservada. Essa restrição busca dar consistência à anotação inicial e será examinada no piloto.

O rótulo descreve uma estrutura. Uma inversão pode ser gramatical e natural em português; marcá-la não significa demonstrar que a frase é incorreta ou incompreensível. Não exigir um julgamento adicional de dificuldade de leitura.

### Exemplos positivos

| Texto | Evidência da inversão | Reordenação para justificar a decisão |
|---|---|---|
| “Emite a certidão o órgão responsável.” | O sujeito “o órgão responsável” vem depois de “emite”. | “O órgão responsável emite a certidão.” |
| “O documento, o cidadão apresenta no atendimento.” | O complemento “o documento” vem antes do sujeito e do verbo. | “O cidadão apresenta o documento no atendimento.” |
| “São emitidas certidões pelo órgão responsável.” | O sujeito “certidões” vem depois de “são emitidas”. | “Certidões são emitidas pelo órgão responsável.” |
| “Existem vagas para atendimento presencial.” | O sujeito “vagas” vem depois de “existem”, embora essa construção seja comum. | “Vagas para atendimento presencial existem.” |

A reordenação é uma ferramenta de análise, sem obrigação de produzir a melhor redação possível. Preservar o sentido e a voz verbal: trocar uma frase passiva por uma ativa não demonstra, por si só, uma inversão.

### Exemplos negativos e exclusões

| Texto | Rótulo | Justificativa |
|---|---|---|
| “O órgão responsável emite a certidão.” | Não | Sujeito, verbo e complemento estão nessa ordem. |
| “Após a análise, o órgão emite a certidão.” | Não | A expressão inicial não altera a sequência principal. |
| “Se o pedido for aprovado, o órgão emite a certidão.” | Não | A condição anterior não inverte os elementos das orações. |
| “A certidão é emitida pelo órgão responsável.” | Não | A voz passiva preserva sujeito antes da locução verbal. |
| “Você solicita o documento e recebe a resposta.” | Não | O sujeito da segunda oração está oculto; isso não constitui inversão. |
| “Solicite o documento pelo portal.” | Não | O imperativo com sujeito implícito não constitui inversão. |
| “O serviço lhe permite consultar o pedido.” | Não | A posição do pronome átono não conta como antecipação de complemento neste protocolo. |
| “Há atendimento presencial.” | Não | “Haver” com sentido de existir não tem sujeito; não há sujeito posposto. |
| “Solicitar segunda via da certidão” | Não | Título no infinitivo, sem inversão identificada pelo recorte. |

Perguntas, construções relativas e exclamativas não recebem “sim” apenas porque um termo exigido por essa construção vem antes do verbo. Por exemplo, “O documento que você solicita fica disponível no portal” não é positivo pela posição de “que”. Fragmentos nominais em títulos e listas não apresentam inversão por ausência de verbo.

Construções com sujeito oracional, como “É necessário apresentar o documento”, ficam fora da detecção de sujeito posposto nesta versão. Se não houver outra inversão abrangida pelo recorte, marcar “não”. Outros casos sintáticos não resolvidos pelas regras devem ir para revisão, com a frase e a análise tentada.

### Contrastes sintáticos encontrados no piloto

Os exemplos abaixo são fictícios. A análise depende da estrutura da oração, e não da presença isolada de “é necessário”, de uma passiva ou de um particípio.

| Texto | Rótulo neste critério | Análise |
|---|---|---|
| “É necessário apresentar o documento.” | Não | O sujeito é oracional; aplica-se a exclusão. |
| “Não é necessário o recolhimento de taxas.” | Sim | “O recolhimento de taxas” é sujeito nominal posposto. Reordenação: “O recolhimento de taxas não é necessário.” |
| “São modalidades do serviço a consulta e a emissão.” | Sim | “A consulta e a emissão” é sujeito composto posposto, mesmo com verbo de ligação. Reordenação: “A consulta e a emissão são modalidades do serviço.” |
| “Será admitida a participação de representantes.” | Sim | Sujeito após a locução passiva. Reordenação: “A participação de representantes será admitida.” |
| “O sistema informa para quais etapas o material foi aprovado.” | Não | A expressão interrogativa da oração subordinada não fundamenta antecipação computável; “o material” vem antes de “foi aprovado”. |
| “Materiais produzidos e certificados pelo laboratório.” | Não | Fragmento nominal com particípios, sem oração que sustente sujeito posposto. |

No piloto, os seis positivos sintáticos foram sustentados por sujeitos pospostos. Não se conclui daí que complementos antecipados estejam ausentes do corpus; essa parte do recorte permanece no manual e precisa ser compreendida pelo anotador.

Frases longas, intercalações e vários assuntos no mesmo parágrafo não recebem este rótulo por essas características isoladamente.

## Procedimento de anotação e tratamento de dúvidas

1. Confirmar que a entrada contém título e seção completa, sem problemas de extração.
2. Ler a entrada inteira antes de decidir os rótulos.
3. Avaliar os três critérios separadamente, consultando as regras e os casos já resolvidos no piloto.
4. Registrar uma evidência literal e uma justificativa para cada “sim”. Para inversão, indicar os elementos envolvidos e uma reordenação que preserve o sentido.
5. Registrar dúvidas, inclusive quando já houver uma ocorrência suficiente para decidir um rótulo.
6. Registrar o tempo gasto, a identificação do anotador e a versão do manual.

Se uma dúvida impedir a decisão de um critério, usar **`null` nesse campo** e o estado **`pendente_revisao`**. Os demais campos podem ser preenchidos quando decididos. Não converter dúvida em “não” e não usar exemplos pendentes no treinamento ou na avaliação final. O resultado final da tarefa continua sendo binário por critério.

Um critério decidido não equivale a um exemplo liberado. Se houver uma sigla inequivocamente não apresentada, mas suspeita impeditiva de corte da definição, pode-se registrar provisoriamente `sigla_sem_apresentacao_previa: 1` com evidência e manter `status: pendente_revisao`. Os outros critérios podem permanecer `null`; mesmo com três valores binários, uma falha de extração não resolvida bloqueia o exemplo. Após a auditoria, revisar os campos afetados antes de concluir.

Usar `nao_iniciada` nas fichas vazias; `pendente_revisao` quando houver impedimento de decisão ou integridade; e `concluida` quando os três critérios estiverem decididos e não restar impedimento. Dúvidas resolvidas ou não impeditivas podem continuar registradas como histórico em exemplos concluídos.

Para resolver uma dúvida, discutir com outro anotador ou fazer revisão documentada, se houver apenas um. É possível consultar fontes linguísticas ou terminológicas durante essa revisão, registrando a fonte e a decisão. Uma consulta pode esclarecer se uma expressão é técnica, mas não pode fornecer à entrada uma explicação que ela não contém. Aplicar a decisão também aos exemplos anteriores afetados.

O anotador não deve saber qual estratégia selecionou o exemplo nem consultar previsões do classificador para decidir os rótulos. A mesma entrada recebe uma única decisão final reutilizável nas duas estratégias.

## Registro da anotação

Manter no conjunto de dados o identificador do exemplo, o identificador do documento de origem, título, definição, URL, data de coleta e, quando disponíveis, órgão e categoria. Esses dados de origem permitem rastrear a coleta e manter as partições separadas por documento.

A anotação deve conter os três rótulos, evidências, justificativas, dúvidas, estado da revisão, identificação do anotador, versão do manual e tempo gasto. Anotações independentes de pessoas diferentes devem ser preservadas separadamente da decisão final.

Nas novas fichas, padronizar cada item de `duvidas` com `criterio` (nome do campo ou `extracao`), `trecho`, `questao`, `impede_conclusao` (booleano), `decisao` (`null` até resolução), `responsavel_decisao` e `fonte` (quando houver consulta ou auditoria). Preservar o histórico das fichas 0.1 sem migração silenciosa. Uma decisão atribuída ao usuário deve corresponder a uma manifestação efetivamente registrada, não a uma inferência do agente.

Registrar o tempo humano observado da leitura até o preenchimento da ficha, incluindo consultas ao manual; interromper a contagem em pausas alheias à tarefa. Registrar separadamente o tempo adicional de discussão ou revisão no relatório, evitando contá-lo duas vezes. Se não houver medição confiável, manter `tempo_segundos: null`. Tempos de IA não estimam esforço humano. Usar identificações distintas para humanos e agentes e não substituir a autoria de uma ficha da IA por uma pessoa que apenas a ratificou.

O registro abaixo é um **exemplo fictício concluído**. Os metadados de coleta devem ser associados pelo identificador do exemplo no corpus.

```json
{
  "id_exemplo": "exemplo_ficticio_001",
  "titulo": "Solicitar uso da água",
  "definicao": "Concede o órgão responsável a outorga para uso da água. Você deve informar o CPF.",
  "rotulos": {
    "termo_tecnico_sem_explicacao": 1,
    "sigla_sem_apresentacao_previa": 1,
    "inversao_ordem_direta": 1
  },
  "evidencias": {
    "termo_tecnico_sem_explicacao": [
      {
        "trecho": "outorga",
        "justificativa": "O termo especializado não tem seu significado explicado."
      }
    ],
    "sigla_sem_apresentacao_previa": [
      {
        "trecho": "CPF",
        "justificativa": "A primeira ocorrência não apresenta o nome completo."
      }
    ],
    "inversao_ordem_direta": [
      {
        "trecho": "Concede o órgão responsável a outorga para uso da água.",
        "justificativa": "O sujeito 'o órgão responsável' está depois do verbo 'concede'.",
        "ordem_direta": "O órgão responsável concede a outorga para uso da água."
      }
    ]
  },
  "duvidas": [],
  "status": "concluida",
  "anotador": "anotador_01",
  "versao_manual": "0.2",
  "tempo_segundos": 90
}
```

Para um rótulo negativo, usar `0` e uma lista de evidências vazia. O valor de tempo acima é apenas ilustrativo; registrar o tempo observado em cada anotação real. Justificativas, evidências, dúvidas e demais campos de anotação não integram a entrada do classificador.

## Revisão no piloto e congelamento do protocolo

Aplicar a versão em revisão a uma pequena amostra de definições reais, seguindo a separação por documento prevista no pipeline. A primeira rodada usou a versão 0.1; a revisão humana deve identificar a versão 0.2. Documentos usados para desenvolver o manual não devem integrar o teste final.

Verificar a frequência de cada rótulo, os tipos de dúvida, o tempo de anotação e a presença de casos positivos e negativos. Examinar especialmente a distinção entre vocabulário técnico e pouco familiar, a correspondência entre sigla e nome completo e a aplicação das exclusões sintáticas.

Com dois anotadores, comparar decisões independentes antes da discussão e medir concordância por critério. Registrar os desacordos e sua resolução. Com um anotador, reanotar uma parcela em outro momento sem consultar as respostas anteriores e registrar essa limitação.

Se o terceiro rótulo aparecer raramente ou gerar desacordos persistentes, revisar o recorte antes do experimento principal. Não acrescentar ocorrências artificiais ao teste para aumentar sua frequência.

Depois dos ajustes, revisar os exemplos afetados e congelar uma versão do manual para treinamento, validação e teste. Não mudar regras para favorecer resultados observados no teste. Registrar qualquer alteração posterior com sua justificativa e os dados que precisam ser reanotados.

### Roteiro de revisão utilizado no piloto

1. **Examinar as orientações da versão 0.2.** Confirmar ou corrigir os novos contrastes terminológicos e sintáticos e as regras de correspondência de siglas. Priorizar os contextos de 783, 1947, 1249, 5224 e 4968; a explicação parcial em 228, 1987 e 244; os casos de siglas em 2445, 2179, 3742, 841 e 4477; e as análises sintáticas de 2179, 288 e 2069. Consultar fontes durante a resolução de dúvidas e registrar seu uso quando necessário. As decisões já registradas no piloto permanecem históricas; a tarefa agora é verificar a aplicação das orientações revisadas.
2. **Fazer uma rodada humana com fichas vazias e cronometragem.** Como proposta prática, anotar 10 dos 20 exemplos, incluindo positivos, negativos e casos discutidos, com IDs e motivo da seleção registrados. O tamanho 10 é uma sugestão, não exigência do pipeline. Receber apenas título, definição e o manual, sem respostas da IA. Salvar a rodada em arquivo separado, por exemplo `data/anotacoes/piloto/revisao_humana_v0.2.jsonl`, mantendo os textos e a autoria. Selecionar casos com base na rodada anterior deve ser feito antes de entregar as fichas ao anotador.
3. **Comparar e resolver divergências após a rodada.** Registrar os rótulos originais, os humanos e a decisão final, distinguindo erro de aplicação e mudança de regra. A participação prévia do usuário na discussão deve ser declarada: ocultar as respostas agora não torna essa revisão totalmente independente. Uma comparação humano–IA não mede concordância entre pessoas.
4. **Com um único anotador humano, reanotar uma parcela posteriormente.** Por exemplo, reanotar 5 casos após alguns dias, sem consultar as próprias respostas anteriores, registrando datas e mudanças. Os números e o intervalo são sugestões práticas. Com duas pessoas, preservar anotações independentes antes da discussão e medir concordância por critério.
5. **Consolidar o protocolo e o orçamento.** Resolver as ambiguidades restantes, reavaliar os exemplos afetados e registrar a decisão de congelamento no histórico do manual. Atualizar o relatório com os tempos humanos, o custo de revisão e as limitações. Só então definir o orçamento B, distinguindo treinamento, validação, teste e piloto, além da união das seleções e de novas seleções nas repetições.

A situação em 7 de dezembro de 2026 é: primeira rodada humana de 10 exemplos e parcela posterior de 5 exemplos realizadas, ambas conferidas com assistência de IA. Os cinco tempos da parcela posterior estão preenchidos, com média de 15 segundos, sem incluir o custo completo da revisão e das justificativas assistidas. As respostas recebidas foram preservadas e a saída posterior revisada está em `data/anotacoes/revisao_humana_pos/anotacoes_revisadas.jsonl`. Ver o [relatório posterior](relatorio_revisao_humana_pos.md) para divergências, limitações e diferenças entre os arquivos históricos. Não há nova pendência de extração para 4833 ou 5332. Guilherme informou ter lido o manual e concordado com suas regras; a versão 0.2 foi congelada nesta data. As decisões assistidas permanecem identificadas como tais, com as respostas humanas originais preservadas. O orçamento B ainda precisa ser definido. O intervalo exato e a ausência de consulta às respostas anteriores não foram confirmados, e não se presume independência humana nesta revisão assistida.

| Versão | Situação | Alteração |
|---|---|---|
| 0.1 | Inicial, para o piloto | Unidade de análise, três critérios, exemplos, regras de revisão e formato de registro. |
| 0.2 | Congelada em 07/12/2026 após concordância de Guilherme | Incorpora o piloto: contexto e explicações parciais, variantes e correspondência de siglas, contrastes sintáticos, triagem de extração, registro de dúvidas e roteiro de revisão humana e cronometragem. Preserva as fichas e o manual 0.1 como históricos. |

## Referências

O [Guia de Edição de Serviços do Gov.br](https://www.gov.br/pt-br/guia-de-edicao-de-servicos-do-gov.br/escrevendo-o-seu-texto) orienta explicar termos técnicos, apresentar o significado de siglas no primeiro uso e usar linguagem direta. Essas orientações fundamentam os três critérios; as regras de agregação e as exceções de anotação são decisões deste experimento.

O [Guia de Comunicação Cidadã do Espírito Santo](https://comunicacaocidada.es.gov.br/diretrizes/use-a-ordem-direta-das-frases/) apresenta a sequência sujeito, verbo e complemento e exemplos de reordenação. O material [Lições de concordância verbal do STF](https://ead.stf.jus.br/cursos/concordancia-verbal/Aula%201/aula1.html), na seção sobre disposição dos termos, fornece apoio para identificar sujeitos antes e depois do verbo. O recorte do terceiro rótulo neste manual é mais restrito que uma classificação de todos os tipos de ordem indireta.
