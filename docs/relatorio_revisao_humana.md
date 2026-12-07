# Revisão humana do piloto — manual 0.2

Em 6 de dezembro de 2026, Guilherme informou ter terminado a anotação dos 10 exemplos sorteados em `data/anotacoes/revisao_humana/`. Após a conferência, autorizou a identificação do anotador, a atualização dos estados, o preenchimento das evidências e justificativas pelo agente e correções linguísticas conforme o manual. Esta rodada é uma **anotação humana com revisão assistida por IA**; as decisões finais não representam respostas humanas independentes das sugestões do agente.

As fichas antes desta revisão assistida foram preservadas em `data/anotacoes/revisao_humana/anotacoes_antes_revisao_assistida.jsonl`. As fichas finais estão em `anotacoes.jsonl`, com `anotador: Guilherme`, `status: concluida` e manual 0.2. Cada ficha contém um registro `revisao_assistida` atribuindo a redação das evidências e a intervenção ao agente. A cópia anterior registra o estado efetivamente salvo, inclusive campos administrativos ainda vazios, e não deve ser interpretada como uma rodada com todos os registros formalmente concluídos.

## Decisões e correções

- Termos técnicos: conforme a orientação de Guilherme, foram aplicados positivos em 288, 228, 998, 4833, 272 e 244, com evidências de outorga, pessoa jurídica, Fundos Estruturados, incentivos fiscais, atribuições regimentais e licitações. As mudanças anunciadas pelo usuário ainda não constavam no arquivo salvo; foram aplicadas pelo agente nesta atualização.
- Em 1987, foi preservado T=0 por decisão de Guilherme: receptoras identifica as éguas no contexto. A justificativa anterior da IA incidia sobre a expressão completa “manejo de receptoras”. A decisão contextual humana não estabelece uma exclusão geral para manejo ou receptoras, nem resolve automaticamente casos futuros.
- Siglas: corrigidos os negativos de 288 (Anatel), 228 (LGPD/ANPD no título), 272 (ANS no título) e 4968 (UFPB). Expansão apenas posterior à primeira ocorrência não satisfaz o manual.
- Inversão: positivos em 288, 4833 e 272, sustentados por sujeitos pospostos, com evidências e reordenações na mesma voz.
- Em 228, corrigido I=1 para I=0: não foi identificada inversão abrangida pelo recorte. Em 4968, a indicação “Última frase” corresponde a uma finalidade inicial e a imperativo com sujeito implícito, que não fundamentam o positivo.
- Em 2069, a indicação “Última frase” foi resolvida como I=0 pelo agente: condição inicial e sujeito oracional de “basta” não fundamentam inversão no recorte. O valor anterior era null.
- Evidências em texto livre foram convertidas ao formato com trecho literal e justificativa. Negativos têm listas vazias; todos os positivos de inversão incluem ordem_direta. Essas justificativas foram redigidas pelo agente, não cronometradas como trabalho humano.

## Resultado final assistido

| Critério | Positivos | Negativos | Pendentes |
|---|---:|---:|---:|
| Termo técnico sem explicação | 6 | 4 | 0 |
| Sigla sem apresentação prévia | 9 | 1 | 0 |
| Inversão da ordem direta | 3 | 7 | 0 |

Os dez tempos humanos informados foram preservados, incluindo os 12 segundos acrescentados pelo usuário para 4968: total de 213 segundos, média de 21,3 segundos e mediana de 13,5 segundos. Esses tempos descrevem o preenchimento humano inicial e não incluem o trabalho posterior de discussão, redação de evidências e revisão assistida. Não usar a média isoladamente como custo do procedimento completo. Não houve cronometragem adicional confiável desta revisão.

## Verificação e continuidade

Foram conferidos os dez registros, IDs, títulos, definições e URLs contra a amostra; valores binários, evidências literais, justificativas, listas vazias nos negativos e reordenações dos positivos sintáticos. Os textos e os tempos não foram modificados nesta revisão assistida. As fichas originais do piloto 0.1 e o sorteio permanecem separados desta rodada.

O manual 0.2 permanece em revisão. A atualização não constitui reanotação humana posterior sem consulta às respostas nem decisão de congelamento do protocolo. Com um único anotador, ainda cabe realizar essa reanotação de uma parcela conforme o pipeline, registrar diferenças e o custo adicional e então consolidar o protocolo. A comparação entre respostas humanas anteriores e decisões finais assistidas não mede concordância independente entre pessoas.
