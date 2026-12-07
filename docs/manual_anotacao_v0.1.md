# Manual de anotação de definições de serviços governamentais

**Versão 0.1 — protocolo inicial para o piloto.**

Este manual orienta a anotação de três características em definições de serviços governamentais: termo técnico sem explicação, sigla sem apresentação prévia e presença de inversão da ordem direta. Os rótulos serão usados para treinar e avaliar o classificador multirrótulo descrito no [pipeline do projeto](pipeline.md).

As regras abaixo são decisões operacionais do experimento, sujeitas à revisão no piloto. A anotação não constitui uma avaliação completa da qualidade do texto nem uma certificação de conformidade com a legislação.

## Unidade de análise e contexto

Cada exemplo corresponde a **uma definição de serviço**, formada por:

1. Título do serviço.
2. Texto integral da seção **“O que é?”**.

Ler nessa ordem. Preservar parágrafos, subtítulos internos, listas e pontuação. Os três critérios consideram todo esse conteúdo; no critério sintático, avaliar apenas as construções abrangidas pela seção correspondente.

Não considerar menus, rodapés, outras seções, páginas vinculadas ou conhecimento sobre versões anteriores da página. Se uma sigla tiver sido apresentada apenas fora da entrada, ela continua sem apresentação para esta tarefa. Links não substituem explicações: considerar seu texto visível, sem abrir o destino para completar o contexto.

Uma definição com vários parágrafos continua sendo um único exemplo. Se o título ou a definição estiver ausente, o texto estiver cortado ou houver conteúdo misturado de outras seções, registrar **problema de extração** e corrigir ou excluir o exemplo antes da anotação final. Não atribuir “não” por falta de conteúdo.

O anotador e o modelo devem receber a mesma entrada textual completa. Se o texto exceder o limite de entrada do modelo, resolver isso na preparação do corpus; não truncar silenciosamente uma definição já anotada.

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

Frases longas, intercalações e vários assuntos no mesmo parágrafo não recebem este rótulo por essas características isoladamente.

## Procedimento de anotação e tratamento de dúvidas

1. Confirmar que a entrada contém título e seção completa, sem problemas de extração.
2. Ler a entrada inteira antes de decidir os rótulos.
3. Avaliar os três critérios separadamente, consultando as regras e os casos já resolvidos no piloto.
4. Registrar uma evidência literal e uma justificativa para cada “sim”. Para inversão, indicar os elementos envolvidos e uma reordenação que preserve o sentido.
5. Registrar dúvidas, inclusive quando já houver uma ocorrência suficiente para decidir um rótulo.
6. Registrar o tempo gasto, a identificação do anotador e a versão do manual.

Se uma dúvida impedir a decisão de um critério, usar **`null` nesse campo** e o estado **`pendente_revisao`**. Os demais campos podem ser preenchidos quando decididos. Não converter dúvida em “não” e não usar exemplos pendentes no treinamento ou na avaliação final. O resultado final da tarefa continua sendo binário por critério.

Para resolver uma dúvida, discutir com outro anotador ou fazer revisão documentada, se houver apenas um. É possível consultar fontes linguísticas ou terminológicas durante essa revisão, registrando a fonte e a decisão. Uma consulta pode esclarecer se uma expressão é técnica, mas não pode fornecer à entrada uma explicação que ela não contém. Aplicar a decisão também aos exemplos anteriores afetados.

O anotador não deve saber qual estratégia selecionou o exemplo nem consultar previsões do classificador para decidir os rótulos. A mesma entrada recebe uma única decisão final reutilizável nas duas estratégias.

## Registro da anotação

Manter no conjunto de dados o identificador do exemplo, o identificador do documento de origem, título, definição, URL, data de coleta e, quando disponíveis, órgão e categoria. Esses dados de origem permitem rastrear a coleta e manter as partições separadas por documento.

A anotação deve conter os três rótulos, evidências, justificativas, dúvidas, estado da revisão, identificação do anotador, versão do manual e tempo gasto. Anotações independentes de pessoas diferentes devem ser preservadas separadamente da decisão final.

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
  "versao_manual": "0.1",
  "tempo_segundos": 90
}
```

Para um rótulo negativo, usar `0` e uma lista de evidências vazia. O valor de tempo acima é apenas ilustrativo; registrar o tempo observado em cada anotação real. Justificativas, evidências, dúvidas e demais campos de anotação não integram a entrada do classificador.

## Revisão no piloto e congelamento do protocolo

Aplicar a versão 0.1 a uma pequena amostra de definições reais, seguindo a separação por documento prevista no pipeline. Documentos usados para desenvolver o manual não devem integrar o teste final.

Verificar a frequência de cada rótulo, os tipos de dúvida, o tempo de anotação e a presença de casos positivos e negativos. Examinar especialmente a distinção entre vocabulário técnico e pouco familiar, a correspondência entre sigla e nome completo e a aplicação das exclusões sintáticas.

Com dois anotadores, comparar decisões independentes antes da discussão e medir concordância por critério. Registrar os desacordos e sua resolução. Com um anotador, reanotar uma parcela em outro momento sem consultar as respostas anteriores e registrar essa limitação.

Se o terceiro rótulo aparecer raramente ou gerar desacordos persistentes, revisar o recorte antes do experimento principal. Não acrescentar ocorrências artificiais ao teste para aumentar sua frequência.

Depois dos ajustes, revisar os exemplos afetados e congelar uma versão do manual para treinamento, validação e teste. Não mudar regras para favorecer resultados observados no teste. Registrar qualquer alteração posterior com sua justificativa e os dados que precisam ser reanotados.

| Versão | Situação | Alteração |
|---|---|---|
| 0.1 | Inicial, para o piloto | Unidade de análise, três critérios, exemplos, regras de revisão e formato de registro. |

## Referências

O [Guia de Edição de Serviços do Gov.br](https://www.gov.br/pt-br/guia-de-edicao-de-servicos-do-gov.br/escrevendo-o-seu-texto) orienta explicar termos técnicos, apresentar o significado de siglas no primeiro uso e usar linguagem direta. Essas orientações fundamentam os três critérios; as regras de agregação e as exceções de anotação são decisões deste experimento.

O [Guia de Comunicação Cidadã do Espírito Santo](https://comunicacaocidada.es.gov.br/diretrizes/use-a-ordem-direta-das-frases/) apresenta a sequência sujeito, verbo e complemento e exemplos de reordenação. O material [Lições de concordância verbal do STF](https://ead.stf.jus.br/cursos/concordancia-verbal/Aula%201/aula1.html), na seção sobre disposição dos termos, fornece apoio para identificar sujeitos antes e depois do verbo. O recorte do terceiro rótulo neste manual é mais restrito que uma classificação de todos os tipos de ordem indireta.
