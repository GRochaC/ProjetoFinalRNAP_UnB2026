# Conferência da revisão humana posterior

Conferência realizada em 7 de dezembro de 2026, com manual 0.2, sobre os cinco exemplos 288, 228, 1249, 998 e 4833. A data desta conferência não comprova a data ou o intervalo entre as anotações humanas nem que as respostas anteriores tenham ficado ocultas. Essas condições não foram confirmadas nesta verificação.

## Preservação e arquivos

`data/anotacoes/revisao_humana_pos/anotacoes.jsonl` foi preservado integralmente como resposta humana recebida. Tem cinco registros com rótulos binários, mas status ainda `nao_iniciada`, anotador vazio e evidências em formato abreviado. A versão normalizada e corrigida está em `anotacoes_revisadas.jsonl`, na mesma pasta, com anotador Guilherme, estado concluída e autoria da revisão atribuída a agente_ia em campo separado. As decisões finais são assistidas por IA; não devem ser usadas para medir estabilidade das respostas humanas originais.

Foram conferidos IDs e ordem contra sorteio e amostra, títulos, definições, URLs e hash da amostra de origem. Na saída revisada, todos os positivos têm evidência literal e justificativa; positivos sintáticos têm reordenação, negativos têm listas vazias. Textos e tempos humanos foram preservados.

## Comparação antes das correções

Comparando a rodada posterior bruta com o arquivo atual de `revisao_humana/anotacoes.jsonl`, há 4/5 coincidências em cada critério, 12/15 decisões coincidentes no total. As diferenças são T em 998 (1 para 0), S em 1249 (1 para 0) e I em 228 (1 para 0). Dois exemplos repetem integralmente os três rótulos anteriores: 288 e 4833.

O arquivo atual da rodada anterior difere do estado assistido descrito no relatório anterior: por exemplo, tem 288 com T=1/S=0/I=0 e sem evidências para o positivo. Por isso, a comparação acima usa explicitamente o estado atual salvo, sem presumir que corresponda ao resultado assistido documentado anteriormente.

Contra a cópia `revisao_humana/anotacoes_antes_revisao_assistida.jsonl`, também há 4/5 coincidências por critério, mas a diferença em T é 288 (0 para 1), em vez de 998. As diferenças em S e I permanecem 1249 e 228. Trata-se de uma descrição pequena e exploratória da repetição de respostas de uma pessoa; não é concordância independente entre pessoas nem prova de correção linguística.

## Correções pelo manual

| ID | T/S/I recebido | T/S/I revisado | Fundamentação |
|---|---|---|---|
| 288 | 1/0/0 | 1/1/1 | Outorga permanece positiva. Anatel não é apresentada. Na oração iniciada por São modalidades, os serviços enumerados formam sujeito posposto. |
| 228 | 0/0/0 | 1/1/0 | Pessoa jurídica delimita o público sem explicação. LGPD e ANPD aparecem primeiro no título sem apresentação. Não foi identificada inversão abrangida pelo recorte. |
| 1249 | 0/0/0 | 0/1/0 | DNIT já ocorre no título; o nome completo posterior no corpo não corrige a primeira ocorrência. |
| 998 | 0/1/0 | 1/1/0 | Fundos Estruturados é categoria financeira necessária ao objeto da consulta e não explicada; CVM continua positiva. |
| 4833 | 0/1/0 | 1/1/1 | Incentivos fiscais não são explicados acessivelmente; TCIF continua positiva. Em será cobrada a TCIF, o sujeito é posposto. |

T = termo técnico sem explicação; S = sigla sem apresentação prévia; I = inversão. Há quatro positivos em T, cinco em S e dois em I na saída assistida. Na resposta humana recebida, há um positivo em T, dois em S e nenhum em I. Os desacordos persistentes se concentram em apresentação no título, sujeito posposto e fronteira de termos especializados; a estabilidade de uma resposta não garante adequação ao manual.

## Tempos e conclusão

Após a atualização de Guilherme, há cinco tempos informados: 12, 13, 19, 5 e 26 segundos, total de 75 segundos e média de 15 segundos. O tempo de 4833 foi sincronizado também na saída revisada, sem alterar seus rótulos ou textos. Não restam tempos ausentes nesta parcela. Esses tempos não incluem a redação completa das justificativas e a correção assistida, portanto não estimam o custo completo de anotação humana.

A parcela posterior foi preenchida e conferida. Não é necessário repetir todo o piloto apenas para ampliar o intervalo. Em 7 de dezembro de 2026, Guilherme informou ter lido o manual e concordado com ele; essa manifestação foi registrada como aceitação das regras, e a versão 0.2 foi congelada para treinamento, validação e teste. As correções assistidas e as respostas brutas continuam separadas e identificadas. O congelamento não comprova anotação humana independente, não confirma o intervalo ou a ausência de consulta às respostas anteriores e não fornece o custo humano completo. Essas limitações permanecem registradas. O próximo passo é definir o orçamento B e implementar as duas estratégias da etapa 5. Qualquer mudança posterior nas regras exige nova versão, justificativa e revisão das anotações afetadas.
