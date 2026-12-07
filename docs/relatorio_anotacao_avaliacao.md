# Relatório da anotação de validação e teste

Data: 7 de dezembro de 2026. Manual 0.2 congelado. Autoria: `agente_ia`, com resolução de oito pendências por Guilherme neste chat na mesma data. A resolução foi assistida pelo agente e não equivale a anotação humana independente.

## Escopo e origem

Não existiam fichas de validação ou teste. Foram preparados e examinados os **400 serviços completos**, 200 de cada partição fixa. As anotações foram salvas em dez lotes de 40, cinco por partição, para permitir retomada. A lista e a ordem vieram exclusivamente de `data/particoes/validacao.jsonl` e `data/particoes/teste.jsonl`; não houve sorteio, seleção adicional, mudança de partição ou inclusão de exemplos do piloto ou do treinamento.

As entradas de origem têm os campos `id`, `nome_servico`, `o_que_e` e metadados da coleta. O mapeamento foi `id` → `id_exemplo`, `nome_servico` → `titulo` e `o_que_e` → `definicao`. IDs inteiros, ordem, texto integral e parágrafos foram preservados. Os metadados da coleta continuam associados pelos IDs nas partições e não foram usados para completar explicações ou apresentar siglas.

| Partição/arquivo | SHA-256 |
|---|---|
| `data/particoes/validacao.jsonl` | `a10a60e714745b9ca05a1386fca9d7bd700f64c507d6a099c949cf80f9f02254` |
| `data/anotacoes/validacao/anotacoes.jsonl` | `bdf12375d112a077d020bfdb77cf9d4fef889ba9f29df20e693a4f677f97ec65` |
| `data/particoes/teste.jsonl` | `650bbddd46eabca92b4cfb47ed57f0db1a20b217c7dd893f86a5a028bfff8ae3` |
| `data/anotacoes/teste/anotacoes.jsonl` | `354547ccdb0d97834731f02c027edb761c9cebcc5ee9d00662a6af161d732604` |
| `docs/manual_anotacao.md` | `b404c62891b67843fb544cd3b63a8bd0b60d9adb408f34fef3a50864053903bc` |

O manual integral, o pipeline e as orientações do README foram lidos. Cada serviço foi lido na sequência título → definição integral, com avaliação separada dos três critérios. Não foram usados classificadores, regras por palavras-chave, expressões regulares ou rótulos históricos para produzir as decisões. Não foram consultados arquivos de estratégia, clusters ou previsões. As decisões locais do usuário no treinamento permanecem históricas e não foram tratadas como rótulos automáticos para serviços diferentes.

Não houve consultas a páginas atuais ou fontes terminológicas externas. Dúvidas foram registradas com trecho, critério, questão, impedimento, decisão, responsável e fonte; na rodada inicial não foi atribuída nenhuma decisão nova ao usuário. Posteriormente, Guilherme respondeu explicitamente aos oito itens apresentados; essas decisões e suas fontes estão registradas nas fichas. Todos os campos `tempo_segundos` permanecem `null`; não foi medido ou estimado custo humano nem registrado tempo de processamento da IA.

## Situação da rodada

**400 examinadas e concluídas: 200 de validação e 200 de teste, sem pendências impeditivas.** Nenhuma ficha permanece sem leitura em `nao_iniciada`.

| Partição | Examinadas | Concluídas | Pendentes |
|---|---:|---:|---:|
| validacao | 200 | 200 | 0 |
| teste | 200 | 200 | 0 |

| Partição | Critério | Positivos | Negativos | Nulos |
|---|---|---:|---:|---:|
| validacao | `termo_tecnico_sem_explicacao` | 108 | 92 | 0 |
| validacao | `sigla_sem_apresentacao_previa` | 143 | 57 | 0 |
| validacao | `inversao_ordem_direta` | 27 | 173 | 0 |
| teste | `termo_tecnico_sem_explicacao` | 112 | 88 | 0 |
| teste | `sigla_sem_apresentacao_previa` | 140 | 60 | 0 |
| teste | `inversao_ordem_direta` | 24 | 176 | 0 |

As contagens abrangem as 400 fichas concluídas. Todos os rótulos são binários; não há nulos. As suspeitas de extração nos IDs 2691 e 3300 foram encerradas pela confirmação de Guilherme, sem alteração textual; os três critérios foram reavaliados sobre as entradas confirmadas e seus rótulos anteriores foram mantidos.

Os positivos sintáticos são sustentados por sujeitos pospostos, incluindo construções com verbos de ligação, passivas e sujeitos dentro de orações subordinadas. A posição regular de relativos, expressões iniciais, sujeitos ocultos e passivas com sujeito anteposto não foram usadas como fundamento isolado. Não se identificou positivo inequívoco baseado exclusivamente em complemento verbal antecipado; isso **não demonstra ausência do fenômeno no corpus**. As dúvidas sobre construções malformadas, intercalação do sujeito na locução e uma passiva reduzida foram resolvidas pelas decisões locais de Guilherme registradas abaixo.

## Resolução humana das oito pendências

Guilherme respondeu aos oito itens apresentados neste chat em 7 de dezembro de 2026. A resposta literal, seu número e a data constam em `fonte`, com `responsavel_decisao: Guilherme`. As questões originais foram preservadas. O campo `impede_conclusao: true` permanece como histórico do impedimento original, encerrado pelo preenchimento de `decisao`. A autoria das fichas continua `agente_ia`, e nenhum tempo humano foi estimado.

| Partição | ID | Critério | Resposta literal | Resultado |
|---|---:|---|---|---|
| Validação | 74 | Inversão | “posposto” | Rótulo 1, reconhecendo sujeito posposto apesar da redação malformada; evidência literal e reordenação passiva incluídas. |
| Validação | 2691 | Extração | “sim” | Confirmada a associação título/definição na mesma página e seção “O que é?” da coleta; rótulos 0/1/0 mantidos após releitura. |
| Validação | 1525 | Sigla | “nome proprio” | GNova tratado como nome próprio; rótulo 0. |
| Teste | 4676 | Sigla | “acronimo” | Sisobra/SisobraPref tratado como acrônimo; primeira ocorrência de Sisobra no título sem expansão sustenta rótulo 1. |
| Teste | 3600 | Sigla | “acronimo” | Gescon tratado como acrônimo; primeira ocorrência no título sem expansão sustenta rótulo 1. |
| Teste | 3328 | Inversão | “sim” | Rótulo 1 pela intercalação do sujeito entre “poderá” e “requerer”, com reordenação na voz ativa. |
| Teste | 3300 | Extração | “sim” | Confirmada a associação título/definição na mesma página e seção “O que é?” da coleta; rótulos 0/0/0 mantidos após releitura. |
| Teste | 4770 | Inversão | “fora” | A construção “mesmo que atendidas todas as condições” fica fora do recorte neste caso; rótulo 0 após releitura das demais orações. |

As confirmações dos IDs 2691 e 3300 encerram as suspeitas de extração com base na manifestação do usuário. O agente não auditou HTML nem consultou páginas atuais; não se presume um procedimento específico de conferência que o usuário não descreveu. As divergências de conteúdo ENCCEJA/certificação profissional e evento/coletivo foram preservadas literalmente.

Não houve correção textual, exclusão, substituição, redistribuição ou nova seleção. As decisões são adjudicações dos casos apresentados, sem alteração do manual 0.2 congelado nem generalização automática a outros exemplos. Em particular, a resposta “fora” no ID 4770 não foi tratada como exclusão geral de todas as orações reduzidas.

O estado anterior foi preservado em `data/anotacoes/historico/2026-12-07_antes_resolucao_avaliacao/`, com as duas saídas JSONL (392 concluídas e oito pendentes), os metadados e a versão anterior deste relatório. As cópias são históricas; os arquivos atuais de cada partição são as saídas para uso posterior.

## Histórico de dúvidas e revisão do agente

Foram registradas **12 dúvidas: 10 resolvidas (2 pelo agente e 8 por Guilherme), nenhuma aberta impeditiva e 2 abertas não impeditivas**.

- **Validação 3279 — resolvida:** na releitura, “ecossistema de Ciência, Tecnologia e Inovações” foi considerado descrição genérica dos atores e soluções da plataforma. Não é necessário dominar distinção técnica específica para compreender o acesso. Termo técnico sem explicação: 0.
- **Validação 2275 — resolvida:** “Arboreto” identifica uma área de visitação do Jardim Botânico. A definição botânica especializada não é necessária para compreender a autorização para fotografar nessa área. Termo técnico sem explicação: 0. Não foi usada explicação de outra entrada para completar o texto.
- **Validação 1755 — aberta não impeditiva:** verificar a correspondência de “ensaio imunoezimático (ELISA)” com o nome completo de ELISA. Fiocruz já ocorre sem expansão no título e sustenta o positivo; a dúvida não altera o rótulo.
- **Validação 1748 — aberta não impeditiva:** o subtítulo “Hepatite E (HAV)” é inconsistente com HEV nos parágrafos seguintes. A associação não foi corrigida nem presumida equivalente. Fiocruz sustenta o positivo de sigla independentemente.

Os positivos sintáticos e as reordenações foram relidos. As reordenações preservam o sentido e a voz; em orações reduzidas já decididas, a forma finita pode explicitar a mesma relação. Na rodada inicial, o ID 4770 foi mantido nulo por dúvida sobre a passiva reduzida. Guilherme posteriormente deixou essa construção fora do recorte; a dúvida está resolvida no histórico e o rótulo final é 0. A enumeração de estimativas de 1ª e 2ª ordem no ID 3178 foi preservada na reordenação para manter a relação entre os dois membros. As revisões iniciais são do mesmo agente; as oito resoluções posteriores têm autoria de Guilherme. A apresentação prévia das dúvidas e interpretações impede tratá-las como anotações humanas independentes.

## Verificações executadas

Comando reproduzível, a partir da raiz:

```bash
python3 -m scripts.verificar_anotacoes_avaliacao
```

A execução passou. O verificador confere JSONL válido e sem linhas vazias; exatamente 200 fichas por partição; IDs únicos, seus tipos e a ordem; igualdade literal de títulos e definições; hashes das fontes; autoria, versão e tempos; rótulos inteiros 0/1 ou nulos; evidências, justificativas e reordenações dos positivos; evidências vazias para negativos e nulos; trechos literais; esquema das dúvidas; e coerência entre dúvidas, rótulos e status.

Também confirmou que candidatos, validação e teste não compartilham IDs, URLs ou pares de título/definição idênticos após normalizar espaços exclusivamente para comparação. Essa conferência não agrupa textos quase duplicados. Permanece a limitação aceita no pipeline: páginas diferentes com textos semelhantes podem causar vazamento e superestimar o desempenho.

Após as oito decisões, o verificador foi executado novamente com sucesso: 200 fichas concluídas por partição, zero rótulos nulos e zero pendências impeditivas. A comparação com as cópias anteriores confirmou alterações restritas às oito fichas envolvidas e preservação dos IDs, ordem, textos, autoria, versão e tempos. Os metadados foram atualizados e conferidos contra a nova verificação.

O manual congelado manteve seu hash. As partições, as seleções, o treinamento e as anotações históricas não foram modificados. Os resultados da verificação, hashes, mapeamento dos campos e limites de uso estão em `data/anotacoes/avaliacao_metadados.json`. O verificador comprova integridade estrutural e textual, sem certificar a correção de cada julgamento linguístico.

## Uso experimental e próximos passos

**Os rótulos de validação e teste foram produzidos por IA. Não equivalem a anotação humana independente, não medem concordância humana nem custo humano.** Como o treinamento também recebeu rótulos de IA, os resultados futuros refletirão, em parte, a reprodução desse protocolo pelo modelo e possíveis vieses compartilhados. A comparação deverá declarar essa origem e distinguir a resolução humana das oito pendências do treinamento e das oito pendências de validação/teste da autoria original das fichas. As duas dúvidas não impeditivas da validação (1755 e 1748) não receberam manifestação do usuário e permanecem abertas como histórico, sem alterar os rótulos decididos.

Validação e teste são comuns às duas estratégias. A validação servirá à escolha de configurações e limiares. O teste deverá permanecer reservado para a comparação final: seus rótulos, dúvidas ou frequências não devem orientar mudança de manual, arquitetura, hiperparâmetros ou limiares. A resolução de dúvidas do teste deve aplicar o protocolo já congelado e ser registrada como adjudicação, sem otimizar resultados de modelos.

Não foram escolhidos modelos, ajustados limiares, executados treinamentos ou calculadas métricas de classificadores nesta rodada. As oito pendências foram resolvidas, as decisões documentadas e os conjuntos revalidados. O próximo passo é preparar configurações comuns e reproduzíveis para os treinamentos das duas estratégias nas três repetições, reservando o teste à avaliação final.
