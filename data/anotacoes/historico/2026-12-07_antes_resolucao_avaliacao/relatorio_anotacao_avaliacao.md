# Relatório da anotação de validação e teste

Data: 7 de dezembro de 2026. Manual 0.2 congelado. Autoria: `agente_ia`.

## Escopo e origem

Não existiam fichas de validação ou teste. Foram preparados e examinados os **400 serviços completos**, 200 de cada partição fixa. As anotações foram salvas em dez lotes de 40, cinco por partição, para permitir retomada. A lista e a ordem vieram exclusivamente de `data/particoes/validacao.jsonl` e `data/particoes/teste.jsonl`; não houve sorteio, seleção adicional, mudança de partição ou inclusão de exemplos do piloto ou do treinamento.

As entradas de origem têm os campos `id`, `nome_servico`, `o_que_e` e metadados da coleta. O mapeamento foi `id` → `id_exemplo`, `nome_servico` → `titulo` e `o_que_e` → `definicao`. IDs inteiros, ordem, texto integral e parágrafos foram preservados. Os metadados da coleta continuam associados pelos IDs nas partições e não foram usados para completar explicações ou apresentar siglas.

| Partição/arquivo | SHA-256 |
|---|---|
| `data/particoes/validacao.jsonl` | `a10a60e714745b9ca05a1386fca9d7bd700f64c507d6a099c949cf80f9f02254` |
| `data/anotacoes/validacao/anotacoes.jsonl` | `df59b6a8c14aafa9ab45bc69fc063aec713b83e3af0b8007053db35519968dbd` |
| `data/particoes/teste.jsonl` | `650bbddd46eabca92b4cfb47ed57f0db1a20b217c7dd893f86a5a028bfff8ae3` |
| `data/anotacoes/teste/anotacoes.jsonl` | `c77cab5ce42bb2c8e73350831940034468a7583f69aa01b9f8c0ea1f1fef7c94` |
| `docs/manual_anotacao.md` | `b404c62891b67843fb544cd3b63a8bd0b60d9adb408f34fef3a50864053903bc` |

O manual integral, o pipeline e as orientações do README foram lidos. Cada serviço foi lido na sequência título → definição integral, com avaliação separada dos três critérios. Não foram usados classificadores, regras por palavras-chave, expressões regulares ou rótulos históricos para produzir as decisões. Não foram consultados arquivos de estratégia, clusters ou previsões. As decisões locais do usuário no treinamento permanecem históricas e não foram tratadas como rótulos automáticos para serviços diferentes.

Não houve consultas a páginas atuais ou fontes terminológicas externas. Dúvidas foram registradas com trecho, critério, questão, impedimento, decisão, responsável e fonte; não foi atribuída nenhuma decisão nova ao usuário nesta rodada. Todos os campos `tempo_segundos` permanecem `null`; não foi medido ou estimado custo humano nem registrado tempo de processamento da IA.

## Situação da rodada

**400 examinadas: 392 concluídas e 8 pendentes.** Nenhuma ficha permanece sem leitura em `nao_iniciada`.

| Partição | Examinadas | Concluídas | Pendentes |
|---|---:|---:|---:|
| validacao | 200 | 197 | 3 |
| teste | 200 | 195 | 5 |

| Partição | Critério | Positivos | Negativos | Nulos |
|---|---|---:|---:|---:|
| validacao | `termo_tecnico_sem_explicacao` | 108 | 92 | 0 |
| validacao | `sigla_sem_apresentacao_previa` | 143 | 56 | 1 |
| validacao | `inversao_ordem_direta` | 26 | 173 | 1 |
| teste | `termo_tecnico_sem_explicacao` | 112 | 88 | 0 |
| teste | `sigla_sem_apresentacao_previa` | 138 | 60 | 2 |
| teste | `inversao_ordem_direta` | 23 | 175 | 2 |

As contagens incluem os critérios já decididos nas fichas pendentes. Há seis rótulos nulos por dúvidas linguísticas e duas fichas pendentes por suspeita de extração com três valores binários provisórios. Esses dois exemplos permanecem bloqueados integralmente até a confirmação da origem e a reavaliação dos critérios afetados. Não se deve reduzir o tamanho de validação ou teste eliminando pendências.

Os positivos sintáticos são sustentados por sujeitos pospostos, incluindo construções com verbos de ligação, passivas e sujeitos dentro de orações subordinadas. A posição regular de relativos, expressões iniciais, sujeitos ocultos e passivas com sujeito anteposto não foram usadas como fundamento isolado. Não se identificou positivo inequívoco baseado exclusivamente em complemento verbal antecipado; isso **não demonstra ausência do fenômeno no corpus**. A fronteira de algumas construções malformadas ou reduzidas foi deixada pendente.

## Pendências para esclarecimento humano

| Partição | ID | Critério | Trecho/problema | Esclarecimento necessário |
|---|---:|---|---|---|
| Validação | 74 | Inversão | “deve ser solicitação de autorização à ANAC.” | A locução está malformada. Reconhecer sujeito posposto apesar do erro, considerar sujeito oculto ou manter análise inconclusiva? |
| Validação | 2691 | Extração | Título: certificado ENCCEJA; definição: “certificação profissional do trabalhador”. | Confirmar que esse título e essa definição pertenciam à mesma página e à seção “O que é?” na coleta. |
| Validação | 1525 | Sigla | “GNova Lab (Laboratório de inovação em governo)” | GNova é nome próprio ou acrônimo que exige expansão? Se for acrônimo, a associação apresentada é suficiente? |
| Teste | 4676 | Sigla | “Sisobra” / “SisobraPref” | A forma é nome próprio do sistema ou acrônimo de expressão que deveria ser apresentada? |
| Teste | 3600 | Sigla | “Gescon” | A forma é nome próprio ou acrônimo que exige expansão? |
| Teste | 3328 | Inversão | “poderá o titular de direitos autorais requerer a intervenção” | O sujeito entre o auxiliar e o infinitivo conta como inversão no recorte que trata a locução como conjunto? |
| Teste | 3300 | Extração | Título: cadastrar evento cultural; instrução: “Para cadastrar um coletivo cultural e divulgá-lo gratuitamente”. | Confirmar se a divergência pertence à seção coletada ou decorre de associação incorreta. |
| Teste | 4770 | Inversão | “mesmo que atendidas todas as condições” | A passiva reduzida, sem auxiliar expresso, está abrangida pelo recorte ou fica fora dele? A análise inicial positiva não foi mantida sem essa decisão. |

As oito questões permanecem abertas e identificadas nas respectivas fichas. Nenhuma entrada foi corrigida, substituída ou excluída. Não foi auditado HTML nem confirmada falha de coleta nos IDs 2691 e 3300. A auditoria de origem deve usar a coleta, quando disponível; uma página atual não pode substituir silenciosamente os textos originais.

## Histórico de dúvidas e revisão do agente

Foram registradas **12 dúvidas: 2 resolvidas pelo agente, 8 abertas impeditivas e 2 abertas não impeditivas**.

- **Validação 3279 — resolvida:** na releitura, “ecossistema de Ciência, Tecnologia e Inovações” foi considerado descrição genérica dos atores e soluções da plataforma. Não é necessário dominar distinção técnica específica para compreender o acesso. Termo técnico sem explicação: 0.
- **Validação 2275 — resolvida:** “Arboreto” identifica uma área de visitação do Jardim Botânico. A definição botânica especializada não é necessária para compreender a autorização para fotografar nessa área. Termo técnico sem explicação: 0. Não foi usada explicação de outra entrada para completar o texto.
- **Validação 1755 — aberta não impeditiva:** verificar a correspondência de “ensaio imunoezimático (ELISA)” com o nome completo de ELISA. Fiocruz já ocorre sem expansão no título e sustenta o positivo; a dúvida não altera o rótulo.
- **Validação 1748 — aberta não impeditiva:** o subtítulo “Hepatite E (HAV)” é inconsistente com HEV nos parágrafos seguintes. A associação não foi corrigida nem presumida equivalente. Fiocruz sustenta o positivo de sigla independentemente.

Os positivos sintáticos e as reordenações foram relidos. As reordenações preservam o sentido e a voz; em orações reduzidas já decididas, a forma finita pode explicitar a mesma relação. No ID 4770, a dúvida sobre a abrangência da passiva reduzida permaneceu registrada e o rótulo foi mantido nulo. A enumeração de estimativas de 1ª e 2ª ordem no ID 3178 foi preservada na reordenação para manter a relação entre os dois membros. Essas revisões são do mesmo agente, não revisões humanas independentes.

## Verificações executadas

Comando reproduzível, a partir da raiz:

```bash
python3 -m scripts.verificar_anotacoes_avaliacao
```

A execução passou. O verificador confere JSONL válido e sem linhas vazias; exatamente 200 fichas por partição; IDs únicos, seus tipos e a ordem; igualdade literal de títulos e definições; hashes das fontes; autoria, versão e tempos; rótulos inteiros 0/1 ou nulos; evidências, justificativas e reordenações dos positivos; evidências vazias para negativos e nulos; trechos literais; esquema das dúvidas; e coerência entre dúvidas, rótulos e status.

Também confirmou que candidatos, validação e teste não compartilham IDs, URLs ou pares de título/definição idênticos após normalizar espaços exclusivamente para comparação. Essa conferência não agrupa textos quase duplicados. Permanece a limitação aceita no pipeline: páginas diferentes com textos semelhantes podem causar vazamento e superestimar o desempenho.

O manual congelado manteve seu hash. As partições, as seleções, o treinamento e as anotações históricas não foram modificados. Os resultados da verificação, hashes, mapeamento dos campos e limites de uso estão em `data/anotacoes/avaliacao_metadados.json`. O verificador comprova integridade estrutural e textual, sem certificar a correção de cada julgamento linguístico.

## Uso experimental e próximos passos

**Os rótulos de validação e teste foram produzidos por IA. Não equivalem a anotação humana independente, não medem concordância humana nem custo humano.** Como o treinamento também recebeu rótulos de IA, os resultados futuros refletirão, em parte, a reprodução desse protocolo pelo modelo e possíveis vieses compartilhados. A comparação deverá declarar essa origem e distinguir a resolução humana das oito pendências do treinamento da autoria das fichas.

Validação e teste são comuns às duas estratégias. A validação servirá à escolha de configurações e limiares. O teste deverá permanecer reservado para a comparação final: seus rótulos, dúvidas ou frequências não devem orientar mudança de manual, arquitetura, hiperparâmetros ou limiares. A resolução de dúvidas do teste deve aplicar o protocolo já congelado e ser registrada como adjudicação, sem otimizar resultados de modelos.

Não foram escolhidos modelos, ajustados limiares, executados treinamentos ou calculadas métricas de classificadores nesta rodada. Primeiro é necessário resolver as oito pendências, revalidar os conjuntos e documentar as decisões. Nenhuma ficha pendente deve entrar no treinamento ou na avaliação final, nem ser descartada silenciosamente. Depois, preparar configurações comuns e reproduzíveis para os treinamentos das duas estratégias nas três repetições, reservando o teste à avaliação final.
