Realize a anotação por IA dos 241 serviços únicos selecionados para treinamento na etapa 6 deste projeto. Prepare as fichas e anote todos os exemplos; não execute o treinamento.

## Preparação

1. Leia integralmente `docs/manual_anotacao.md` (versão 0.2 congelada), `docs/pipeline.md` e as instruções pertinentes do `README.md`.
2. Use exclusivamente `data/selecoes/uniao_para_anotar.jsonl` como lista e ordem dos exemplos. Confira se há 241 registros e IDs únicos. Se houver divergência, registre-a e esclareça a origem antes de prosseguir.
3. Não consulte os arquivos de seleção por estratégia, clusters, metadados de seleção, rótulos anteriores desses exemplos ou previsões de classificadores. Não refaça seleções, não altere partições e não acrescente exemplos de validação, teste ou piloto.
4. Crie `data/anotacoes/treinamento/anotacoes.jsonl`, com uma ficha por entrada e na mesma ordem. Preserve literalmente `id_exemplo`, `titulo` e `definicao`, incluindo parágrafos. Confira os nomes dos campos na entrada antes de mapear o ID. Os metadados de coleta podem continuar associados pelo identificador no corpus; não são contexto para classificar.
5. Se já houver fichas preenchidas nesse destino, preserve-as e confira sua correspondência com a entrada antes de retomar. Não sobrescreva anotações anteriores nem suas autorias silenciosamente. Salve o progresso em lotes para permitir retomada sem perda.

## Estrutura das fichas

Use os seguintes campos, conforme o manual:

```json
{
  "id_exemplo": "ID original, preservando seu tipo",
  "titulo": "Título original",
  "definicao": "Definição integral original",
  "rotulos": {
    "termo_tecnico_sem_explicacao": null,
    "sigla_sem_apresentacao_previa": null,
    "inversao_ordem_direta": null
  },
  "evidencias": {
    "termo_tecnico_sem_explicacao": [],
    "sigla_sem_apresentacao_previa": [],
    "inversao_ordem_direta": []
  },
  "duvidas": [],
  "status": "nao_iniciada",
  "anotador": null,
  "versao_manual": "0.2",
  "tempo_segundos": null
}
```

## Anotação

- Leia o título e depois a definição inteira de cada serviço. Avalie os três critérios separadamente, aplicando todas as regras, exceções e casos do manual. Não substitua a leitura por palavras-chave, expressões regulares ou cópia de rótulos históricos.
- Use `1` para presença e `0` para ausência. Uma ocorrência inequívoca basta para um positivo; um negativo exige verificar toda a entrada.
- Para termo técnico, aplique as três condições do manual. Não considere toda palavra formal ou pouco familiar um termo técnico e não conte uma sigla sem expansão automaticamente nos dois critérios.
- Para siglas, confira a apresentação na primeira ocorrência, a correspondência com o nome completo e as exceções previstas no manual.
- Para inversão, aplique o recorte de sujeito posposto e complemento verbal antecipado. Voz passiva, sujeito oculto, expressões iniciais e fragmentos nominais não constituem automaticamente positivos.
- Para cada positivo, registre ao menos um objeto com `trecho` literal e `justificativa` na lista de evidências correspondente. Para inversão, identifique os elementos sintáticos na justificativa e inclua `ordem_direta`, preservando o sentido e a voz verbal. Para negativos, use lista de evidências vazia.
- O contexto de avaliação é apenas título e definição. Não use outras seções, URLs, órgãos ou conhecimento externo para fornecer explicações ausentes. Consultas linguísticas ou terminológicas para resolver dúvidas são permitidas pelo manual, com fonte e decisão registradas; não equivalem a uma explicação presente na entrada.
- Não corrija, complete, resuma ou trunque os textos. Uma redação inadequada não comprova falha de extração. Se houver suspeita impeditiva de integridade, registre-a e mantenha a ficha pendente; não substitua o texto por uma página atual nem exclua o serviço.
- Padronize cada dúvida com `criterio` (campo do rótulo ou `extracao`), `trecho`, `questao`, `impede_conclusao` (booleano), `decisao` (`null` até resolução), `responsavel_decisao` e `fonte` (`null` se não houver). Preserve dúvidas resolvidas como histórico. Não atribua decisões ao usuário sem manifestação registrada.
- Se uma dúvida impedir a decisão de um critério, mantenha esse rótulo em `null` e use `pendente_revisao`. Os demais podem ser preenchidos quando decididos. Não transforme incerteza em negativo. Uma falha de extração não resolvida impede concluir a ficha mesmo com três rótulos binários.
- Use `anotador: agente_ia` nas fichas que você anotar e `versao_manual: 0.2`. Use `concluida` somente quando os três critérios estiverem decididos e não restar impedimento. Não deixe fichas sem leitura como concluídas; ao fim, todos os 241 exemplos devem ter sido examinados, ainda que alguns fiquem pendentes.
- Mantenha `tempo_segundos: null`: esta rodada não mede tempo humano. Caso registre duração de processamento da IA, use um campo separado, documentado no relatório.

## Verificação e entrega

1. Verifique programaticamente JSONL válido; exatamente 241 fichas; mesmos IDs, tipos, ordem e textos da entrada; ausência de duplicatas; rótulos restritos a `0`, `1` ou `null`; versão e autoria corretas; consistência entre dúvidas, rótulos e status.
2. Confira evidência e justificativa para cada positivo, `ordem_direta` para cada positivo sintático e listas vazias para negativos. Verifique se cada trecho de evidência ocorre literalmente no título ou na definição da própria ficha. Releia os casos sinalizados pelo verificador; não altere textos para fazer a verificação passar.
3. Crie `docs/relatorio_anotacao_treinamento.md` com a origem e o hash SHA-256 da entrada, versão do manual, autoria, quantidade examinada, contagens de positivos/negativos/nulos por critério, contagens por status, dúvidas e decisões, problemas de extração e IDs que exigem revisão humana. Diferencie ausência de positivos na amostra de ausência do fenômeno no corpus.
4. Declare no relatório que os rótulos foram produzidos por IA: esta rodada não mede concordância humana nem custo humano e não equivale a anotação humana independente. A comparação posterior das estratégias deverá explicitar essa origem dos rótulos.
5. Não modifique o manual congelado, arquivos de origem, seleções ou anotações históricas. Não exclua pendentes para reduzir silenciosamente o orçamento de alguma condição, não redistribua exemplos e não treine modelos. Pendentes deverão ser resolvidos antes do treinamento.

Na resposta final, informe os arquivos produzidos, as verificações executadas, o total concluído e os IDs pendentes com o motivo. Não afirme que a etapa 6 inteira foi concluída, pois ela também inclui o treinamento.
