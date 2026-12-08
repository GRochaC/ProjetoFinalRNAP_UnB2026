# Seleção de dados para avaliação de linguagem simples

Projeto de comparação entre seleção aleatória e seleção por diversidade semântica para treinar um avaliador de textos de serviços governamentais, com o mesmo orçamento de anotação.

## Estado atual

- Corpus com 5.339 serviços: 4.939 candidatos, 200 exemplos de validação e 200 de teste.
- Seleções concluídas: 50 exemplos por estratégia para cada semente (67, 42 e 69), com 241 serviços únicos na união.
- Anotações, conjuntos de treinamento e auditoria de tokenização disponíveis.
- Seis treinamentos concluídos e retorno leve conferido em `data/retorno_colab/`.
- Avaliação final no teste concluída e conferida: macro-F1 médio de 0,6227 (aleatório) e 0,6550 (diversidade).
- Etapa 8 consolidada no escopo básico: [interpretação, exemplos, custos e limitações](docs/interpretacao_resultados.md), sem revisão exaustiva dos erros.
- Para futuros treinamentos, o notebook usa salvamento local e snapshots verificados no Drive, em uma pasta v2 separada do experimento atual.

Os três critérios são termo técnico sem explicação, sigla sem apresentação prévia e inversão da ordem direta, conforme o [manual de anotação 0.2](docs/manual_anotacao.md). Os rótulos foram produzidos por IA, com adjudicações humanas documentadas; não constituem uma avaliação humana independente.

## Organização

```text
trabalho_2/
├── configs/                  # Modelo e hiperparâmetros de treinamento
├── data/
│   ├── brutos/               # Coleta original
│   ├── processados/          # Corpus deduplicado e estatísticas
│   ├── particoes/            # Candidatos, validação, teste e divisão
│   ├── anotacoes/            # Piloto, revisões, treino, validação e teste
│   ├── embeddings/           # Auditorias e vetores locais
│   ├── selecoes/             # Subconjuntos aleatórios e por diversidade
│   └── treinamento/          # Dados preparados e auditoria BERTimbau
├── docs/                     # Manuais, relatórios, artigos e relatório LaTeX
├── notebooks/                # Notebook de treinamento no Colab
├── prompts/                  # Instruções para anotação assistida
├── scripts/                  # Coleta, seleção, verificações e treinamento
├── tests/                    # Testes automatizados
├── .gitignore
├── requirements.txt
├── requirements-colab.txt
└── README.md
```

As configurações de coleta ficam em `scripts/config.py`; as do modelo e do treinamento, em `configs/`. Os logs de futuras coletas são salvos em `logs/scrapper.log`, com criação automática da pasta.

Em `scripts/config.py`, caminhos relativos partem da raiz do projeto. Executar os comandos abaixo a partir dessa raiz; argumentos relativos de linha de comando podem depender do diretório atual.

## Ambiente local

Para recriar o ambiente de CPU, usar Python 3.12, como no ambiente atual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt -r requirements-colab.txt
```

`requirements.txt` contém as dependências de coleta e seleção; `requirements-colab.txt` fixa a versão de Transformers usada no treinamento. No Colab, seguir o notebook, que preserva o PyTorch com CUDA do ambiente.

## Coleta e preparação do corpus

As etapas abaixo já foram realizadas. Para uma nova coleta, revisar primeiro `scripts/config.py`:

```bash
python -m scripts.scrapper
python -m scripts.analise_exploratoria
python -m scripts.separar_corpus
```

As etapas são executadas separadamente. A coleta recusa sobrescrever uma saída com conteúdo. A análise atualiza os arquivos processados. A separação recusa sobrescrever `data/particoes/`, pois a divisão já realizada deve permanecer fixa.

O corpus e as partições existentes são mantidos no repositório; não é necessário repetir essas etapas para usá-los.

## Piloto de anotação

O piloto original reuniu 20 exemplos da partição de candidatos, com semente 42 e ordenação prévia por ID. Os arquivos dessa rodada estão em `data/anotacoes/piloto/`; as decisões estão no [relatório do piloto](docs/relatorio_piloto.md).

Na configuração atual, `scripts/preparar_piloto.py` sorteia **cinco exemplos da amostra do piloto** para `data/anotacoes/revisao_humana_pos/`, usando o manual 0.2. Executá-lo não recria o piloto original. O script preserva as partições e recusa sobrescrever a saída existente. A revisão posterior já está documentada no [relatório correspondente](docs/relatorio_revisao_humana_pos.md).

Em `data/anotacoes/piloto/`:

- `amostra.jsonl` preserva os registros de origem completos, incluindo URL, órgão e data da coleta.
- `sorteio.json` registra a semente, o método, os IDs e o hash SHA-256 do arquivo de candidatos.
- `anotacoes.jsonl` contém as fichas da rodada, já preenchidas; o preparador gera fichas em branco para uma nova amostra.

Para anotar, editar as fichas seguindo o [manual de anotação](docs/manual_anotacao.md). Ler `titulo` e depois `definicao`, preservando os parágrafos. Preencher os três rótulos com `0` ou `1`, as evidências e justificativas de cada positivo, dúvidas, identificação do anotador e tempo observado em segundos. Para inversão, incluir também `ordem_direta` na evidência. Os campos começam em `null`; isso significa que ainda não foram preenchidos, não um rótulo negativo.

Trocar `status` de `nao_iniciada` para `concluida` ao terminar ou para `pendente_revisao` se uma dúvida impedir a decisão, mantendo o rótulo correspondente em `null`. Registrar problemas de extração nas dúvidas e mantê-los pendentes até correção ou exclusão documentada. Não preencher o tempo com uma estimativa fictícia.

Após a rodada, examinar positivos e negativos por critério, dúvidas e tempos, revisar o manual e reavaliar os exemplos afetados. Com um único anotador, revisar uma parcela em outro momento e registrar essa limitação antes de congelar o protocolo. Os exemplos do piloto continuam identificados como candidatos; não devem ser transferidos para o teste final.

Para conferir as anotações atuais de treinamento e avaliação:

```bash
python -m scripts.verificar_anotacoes_treinamento
python -m scripts.verificar_anotacoes_avaliacao
```

Esses verificadores conferem a integridade das fichas; não executam a avaliação do classificador no teste.

## Embeddings para a seleção (etapa 5)

O modelo fixado é `intfloat/multilingual-e5-small`, revisão
`614241f622f53c4eeff9890bdc4f31cfecc418b3`. As sementes de seleção são 67, 42 e 69,
com orçamento de 50 exemplos por estratégia em cada repetição.

Para auditar os comprimentos, sem gerar vetores:

```bash
python -m scripts.gerar_embeddings
```

O tokenizer é baixado automaticamente para `.cache/huggingface/` no projeto.
O script usa somente título e definição dos candidatos, em ordem crescente de ID,
com o prefixo `query: `, e salva em `data/embeddings/blocos_v1/` a auditoria, o hash da entrada
e as versões das bibliotecas. A saída existente é protegida contra sobrescrita;
use `--saida outro/caminho` para uma nova execução.

Para gerar os vetores e seus IDs em uma execução nova:

```bash
python -m scripts.gerar_embeddings --gerar
python -m scripts.selecionar_exemplos
```

O primeiro comando também baixa os pesos se necessário. Textos longos são divididos
em blocos contíguos, sem sobreposição, com até 512 tokens incluindo prefixo e tokens
especiais. O título aparece no início da entrada e não é repetido nos blocos seguintes.
Cada bloco recebe `query: `; seus vetores são normalizados com L2 e combinados por
média ponderada pela quantidade de tokens de conteúdo, excluindo prefixo e tokens
especiais. O vetor final é normalizado novamente. Os 4.939 candidatos resultam em
5.063 blocos; 124 entradas precisam de dois blocos. Os lotes são organizados por
comprimento para reduzir padding, restaurando a ordem original antes da agregação.

A seleção aleatória sorteia 50 candidatos sem reposição por semente. A seleção por
diversidade executa KMeans com 50 clusters e 10 inicializações por semente e escolhe
o exemplo mais próximo do centro **dentro de cada cluster**. Os vetores são comuns
às três repetições. Os scripts não usam anotações nem acessam validação e teste.

As seis seleções, a atribuição dos clusters e os metadados são salvos em
`data/selecoes/`, com uma pasta por semente. `uniao_para_anotar.jsonl` contém apenas
ID, título e definição, sem indicar a estratégia, em ordem embaralhada com semente
42. Os metadados registram as sobreposições, versões, hashes e tempos de seleção.
O tempo de geração de embeddings é registrado separadamente.

A execução local foi concluída: 4.939 vetores de 384 dimensões, seis seleções
de 50 exemplos e uma união de 241 serviços únicos para a etapa de anotação.
Os vetores binários são ignorados pelo Git; as seleções e os metadados são mantidos.

Os arquivos existentes não são sobrescritos. Após clonar o repositório, gerar os vetores em uma pasta nova, pois a pasta versionada já contém metadados da execução original:

```bash
python -m scripts.gerar_embeddings --gerar --saida /tmp/rnap-embeddings
python -m scripts.selecionar_exemplos --embeddings /tmp/rnap-embeddings --saida /tmp/rnap-selecoes
```

Com o modelo já em cache, é possível executar sem rede usando `HF_HUB_OFFLINE=1`.
Após uma interrupção, `embeddings_gerados: false` indica saída incompleta, que não
deve alimentar a seleção. Preserve essa pasta e use uma nova saída para reiniciar.

## Preparação dos treinamentos

Com as anotações concluídas, execute:

```bash
python3 -m scripts.preparar_treinamento
```

A saída em `data/treinamento/preparado_v1/` contém seis conjuntos de 50 exemplos
(aleatório e diversidade para as sementes de seleção 67, 42 e 69), a validação
comum de 200 exemplos e `manifesto.json` com hashes das fontes e saídas. A ordem
das três posições de `labels` está registrada no manifesto. Cada entrada contém
somente ID, título e definição concatenados com dois saltos de linha, e rótulos;
evidências e justificativas não entram no classificador. Os textos são integrais.

O preparador exige fichas concluídas sob o manual 0.2 e rótulos binários, confere
os textos contra as seleções e verifica a separação de IDs das partições.
As anotações do teste não são lidas nem exportadas; somente os IDs da partição
de teste são usados para verificar sobreposição. As verificações de origem e
de evidências continuam disponíveis nos verificadores de anotação.

O preparador não executa treinamento. Modelo, tratamento de textos longos e
hiperparâmetros estão definidos nas configurações e nas seções seguintes.
As sementes registradas nas seleções são sementes de seleção.

Saídas existentes são protegidas; use `--saida /tmp/rnap-treino` para reproduzir
em outra pasta. Verificação da preparação:

```bash
python3 -m unittest discover -s tests -p 'test_preparar_treinamento.py'
```

## BERTimbau e auditoria de entrada

O modelo aceito é `neuralmind/bert-base-portuguese-cased`, revisão
`94d69c95f98f7d5b2a8700c420230ae10def0baa`. A configuração está em
`configs/bertimbau_base_v1.json`. A entrada não recebe o prefixo `query:` usado
anteriormente pelo E5 na seleção. O tokenizer preserva maiúsculas/minúsculas.

```bash
.venv/bin/python -m scripts.auditar_tokenizacao --offline
```

O comando acima exige o tokenizer e a configuração já baixados no cache
local, que não é versionado. Em outra máquina, remova `--offline` para baixá-los.
Não baixa os pesos. Use `--saida /tmp/rnap-auditoria` se a saída padrão já existir.

A auditoria em `data/treinamento/auditoria_bertimbau_v1/` registra comprimentos
por serviço e hashes das entradas preparadas. Cinco dos 200 serviços de validação
excedem 512 tokens; nas seis seleções de treino, as quantidades são:

| Semente | Aleatório | Diversidade |
|---|---:|---:|
| 67 | 2 | 6 |
| 42 | 1 | 5 |
| 69 | 0 | 6 |

Os serviços longos desta auditoria precisam de dois blocos cada. O maior serviço
tem 787 tokens, incluindo os dois especiais antes da divisão. Os blocos contêm
até 510 tokens de conteúdo, com `[CLS]` e `[SEP]` em cada bloco. Não há descarte
nem sobreposição; o título aparece somente no início. `dividir_tokens`, em
`scripts/auditar_tokenizacao.py`, é reutilizado no treinamento.

Na arquitetura implementada, o encoder produz uma representação `[CLS]` por bloco;
a média ponderada pelos tokens de conteúdo produz uma representação por
serviço. Dropout e uma camada linear produzem três logits. A perda é
calculada por serviço, sem propagar seu rótulo como se cada bloco fosse um
exemplo independente. A divisão pode separar uma construção sintática ou uma
sigla de sua apresentação e não permite atenção entre blocos; a agregação é uma
aproximação, comum às duas estratégias.

### Execução no Google Colab

O notebook disponível executa primeiro um ensaio curto para verificar memória,
tempo e salvamento; depois, seis ajustes a partir do mesmo checkpoint original,
com a mesma configuração. As sementes, hiperparâmetros, seleção de checkpoint e
limiares estão fixados em `configs/treinamento_colab_v1.json`. O teste permanece
reservado à avaliação final.

No Colab, selecione um ambiente com GPU em **Ambiente de execução → Alterar tipo
de ambiente de execução** e confirme a disponibilidade com
`torch.cuda.is_available()`. A disponibilidade de GPU varia, e o estado da máquina
virtual é temporário; checkpoints e resultados deverão ser persistidos no Drive
ou baixados. Consulte a [FAQ oficial do Colab](https://research.google.com/colaboratory/faq.html).

Verificação da auditoria:

```bash
python3 -m unittest discover -s tests -p 'test_auditar_tokenizacao.py'
```

## Notebook e treinamento no Colab

Abra `notebooks/treinar_colab.ipynb` no Google Colab usando **Arquivo → Fazer upload
de notebook**. Selecione uma GPU e siga as células na ordem.

Para **novos treinamentos**, o pacote de entrada é `dist/rnap_colab_v2.zip`; envie esse arquivo
quando a célula de upload pedir. A pasta `dist/` é ignorada pelo Git, portanto
gere o pacote localmente após clonar o repositório. Ele contém apenas código necessário,
configurações, os seis treinos e a validação comum. Não inclui cache, credenciais,
anotações históricas ou dados de teste. O notebook valida os hashes do pacote.
Os pesos do BERTimbau são baixados no Colab, na revisão fixada.

Para gerar o pacote de entrada em uma cópia recém-clonada:

```bash
python -m scripts.empacotar_colab
```

O empacotador recusa sobrescrever uma saída existente. Para criar outra versão,
use `--saida /tmp/rnap_colab_v2.zip`. Se alterar deliberadamente o gerador do
notebook, atualize também o notebook versionado com
`python -m scripts.criar_notebook_colab`.

### Regras fixadas para as seis execuções

`configs/treinamento_colab_v1.json` define fine-tuning completo em float32, AdamW,
taxa de aprendizado 2e-5, weight decay 0,01 (exceto vieses e normalizações), batch
de dois serviços, acumulação de quatro lotes e clipping de gradientes em 1,0.
O último batch efetivo pode ser menor que oito; a perda é normalizada pelo número
real de serviços. Dropout do classificador: 0,1. O dropout original do encoder é
preservado. Os blocos de um serviço são agregados antes da classificação.

O horizonte máximo é de 20 épocas, com warmup nos primeiros 10% dos passos
(arredondado para baixo) e decaimento linear até o horizonte fixado. A parada
ocorre após quatro épocas sem melhora da BCE média da validação maior que
0,0001. O melhor checkpoint usa a mesma regra; empates preservam a época anterior.
O macro-F1 com limiar 0,5 é registrado por época, mas não escolhe o checkpoint.

Depois de escolhido o checkpoint, cada limiar é ajustado em uma grade de 0,10
a 0,90, com passo 0,05, pelo maior F1 do critério na validação. Empates preferem
o limiar mais próximo de 0,5 e depois o maior. Se faltar uma classe na validação,
o limiar fica em 0,5. As métricas ajustadas de validação não são estimativas
independentes de desempenho: essa partição foi usada para ajuste.

Os pares das sementes de seleção 67, 42 e 69 usam, respectivamente, sementes de
treinamento 67, 42 e 69. Cada execução começa do checkpoint BERTimbau original,
com inicialização igual do classificador dentro de cada par. Não há transferência
de pesos entre execuções. A comparação reúne a variação da seleção e do ajuste
nos três pares; não isola separadamente cada fonte de variabilidade.

### Ensaio, retomada e retorno ao projeto

A célula 6 executa uma época em oito exemplos de treino e oito de validação,
separada em `ensaio/`. Ela verifica a viabilidade na GPU e não fornece resultados
experimentais. A célula 7 executa os seis treinamentos completos em `principal/`.
Os novos resultados ficam no Drive em `RNAP_trabalho2/bertimbau_v2/`; o notebook guarda
também o ZIP de origem para conferir a identidade do código nas sessões futuras.
O ZIP v1, os seis modelos já treinados em `bertimbau_v1/` e o notebook de teste
da execução atual são preservados. Não é necessário trocar de pacote ou repetir
treinamentos para usar a melhoria em uma série futura. Para avaliar uma nova
série v2, ajuste a pasta de treinamentos no notebook de teste; a avaliação em
andamento continua lendo a v1.

`scripts/treinar_colab_seguro.py` executa o loop original no disco local
(`/content/rnap_trabalho_v2`). Ao concluir cada época, copia `ultimo.pt`,
`melhor.pt`, o histórico e os metadados para um novo diretório em `_snapshots/`
no Drive. Cada cópia é lida novamente e conferida por SHA-256; `snapshot.json`
é escrito por último, confirmando que o conjunto pode ser restaurado. O Drive
não recebe renomeações de checkpoints temporários. A escrita atômica por rename
continua sendo usada apenas no disco local.

Durante o treino, são mantidos dois snapshots; após publicação final conferida,
fica um snapshot completo de retomada, além do melhor modelo e arquivos leves
nos caminhos usuais. Cópias parciais não são restauradas. Na sessão seguinte,
é escolhido o snapshot íntegro mais recente; se estiver corrompido, tenta-se o
anterior. Se houver snapshots registrados e nenhum íntegro, a execução falha
explicitamente em vez de descartar o progresso e começar do zero.

A sincronização tenta novamente até três vezes. Se continuar falhando, a execução
para com os arquivos locais preservados: **mantenha a sessão aberta**, corrija
espaço/conexão e repita a célula. Se a máquina virtual for perdida, só o trabalho
posterior ao último snapshot confirmado precisará ser refeito. O resultado final
é publicado com hashes e marcador `publicacao.json`; `salvamento.json` registra
a política e os hashes do código de persistência e acompanha a exportação leve.

**AVISO DE ARMAZENAMENTO:** confira a cota real pela interface do Google Drive
antes de começar. Reserve **pelo menos 25 GB livres para a nova série**, além
dos arquivos existentes: aproximadamente 15 GB persistidos ao final e pico perto
de 19 GB durante sincronizações, mais cerca de 2,6 GB se exportar os modelos.
São estimativas para os seis treinamentos e o ensaio; cópias com falha, lixeira
e outros arquivos podem aumentar o consumo. A informação de disco do Drive
montado não confirma a cota real da conta. O fluxo exige também pelo menos 8 GB
livres no disco local antes de cada execução. Espaço em disco não é RAM ou VRAM.

Na retomada, mudanças de configuração, arquivos, versões, dispositivo ou modelo
da GPU são recusadas: nesse caso, use outra pasta para uma nova série. O controle
de sementes e os algoritmos determinísticos não prometem igualdade entre
ambientes diferentes. Não treine apenas uma das estratégias com uma configuração
alterada. Se o ensaio falhar, traga o erro antes das execuções principais.

A célula 8 baixa `resultados_colab_<data>.zip`, leve e suficiente para analisarmos
curvas, limiares e previsões de validação. Salve-o localmente em
`data/retorno_colab/` para análise posterior. A célula 9 gera opcionalmente
`modelos_colab_<data>.zip`, que inclui os seis melhores checkpoints. Preserve
os checkpoints no Drive para a inferência posterior no teste. Nenhum resultado
de teste é calculado neste notebook.

Validação local: testes com um BERT de uma camada e pesos aleatórios verificam
o fluxo completo, gradientes no encoder, agregação por serviço, equivalência da
acumulação com batch maior e retomada após interrupção com pesos e previsões
idênticos à execução contínua. Testes adicionais verificam os pacotes, hashes,
exportação parcial e compilação das células. Isso não substitui o ensaio do
BERTimbau completo em GPU, ainda não executado neste ambiente.

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_treinar_avaliador.py'
.venv/bin/python -m unittest discover -s tests -p 'test_pacote_colab.py'
.venv/bin/python -m unittest discover -s tests -p 'test_persistir_checkpoints.py'
```

## Avaliação final no teste — etapa 7

A entrada está congelada em `data/avaliacao/preparado_v1/`: 200 serviços,
título e definição integral e três rótulos na mesma ordem do treinamento.
O manifesto registra hashes das fontes e da entrada preparada. A preparação
confere as fichas, os textos da partição original e a ausência de sobreposição
por ID, URL e texto exato normalizado com candidatos/validação, além dos IDs
dos conjuntos efetivamente preparados para treinamento. Não exclui páginas
quase duplicadas. Os rótulos são de IA com adjudicações humanas documentadas.

Para reproduzir os artefatos, use pastas de saída novas se já existirem:

```bash
.venv/bin/python -m scripts.preparar_teste
.venv/bin/python -m scripts.empacotar_teste_colab
```

O segundo comando gera `dist/rnap_teste_colab_v1.zip` e o notebook
`notebooks/avaliar_teste_colab.ipynb`. Abra esse notebook no Colab após concluir
os seis treinamentos e conferir localmente o ZIP leve da etapa 6. Envie o
**pacote de teste**, separado do pacote de treinamento. Ele usa outra pasta em
`/content/`, lê os checkpoints do Drive em `RNAP_trabalho2/bertimbau_v1/` e salva
a avaliação em `RNAP_trabalho2/teste_cpu_v1/` por padrão. Se a cota de GPU estiver
esgotada, selecione **Nenhum** como acelerador no Colab e mantenha
`USAR_GPU = False` na primeira célula. O notebook passa `--cpu` ao avaliador e
usa os mesmos checkpoints e limiares. A inferência será mais lenta; o tempo
depende da CPU alocada. Para GPU, altere `USAR_GPU = True`; a saída será
`RNAP_trabalho2/teste_v1/`. Use o mesmo dispositivo nas seis avaliações e
registre eventuais diferenças numéricas entre CPU e GPU. Não é necessário baixar os modelos.
Não execute a avaliação enquanto a célula de treinamento estiver rodando.

O notebook primeiro confere as seis conclusões, hashes dos checkpoints,
configurações, dados, código, históricos, épocas e limiares. A regra de escolha
dos limiares é reconferida **somente nas previsões de validação**. Depois, em
célula separada, aplica os modelos ao teste com o mesmo processamento de blocos,
sem ajustar qualquer parâmetro. Localmente, com os artefatos completos:

```bash
.venv/bin/python -m scripts.avaliar_teste --resultados CAMINHO_DOS_TREINOS --conferir
.venv/bin/python -m scripts.avaliar_teste --resultados CAMINHO_DOS_TREINOS --saida data/avaliacao/resultados_v1 --cpu
```

`CAMINHO_DOS_TREINOS` deve conter `principal/semente_67/aleatorio/` e as outras
cinco execuções. Sem `--cpu`, o avaliador exige CUDA. A auditoria não roda
inferência nem baixa modelos. A avaliação persiste um protocolo antes da
primeira inferência. Se interrompida, pode ser reexecutada com os mesmos caminhos:
reutiliza resultados completos conferidos, recusando mudanças de protocolo,
artefatos ou ambiente.

Cada execução produz `previsoes_teste.jsonl`, com IDs, rótulos, probabilidades e
predições, e `resultado.json`, com macro-F1, precisão/ revocação/F1 por critério,
contagens de confusão, limiares, época e tempos. `metricas.csv` reúne as métricas
das seis execuções; `comparacao.json` apresenta os três deltas pareados
**diversidade menos aleatório**, médias, desvio padrão amostral e extremos.
Com apenas três pares, a comparação é descritiva, sem intervalo de confiança
ou afirmação de significância. O tempo de inferência exclui carregamento e
tokenização; o de treinamento é o loop registrado, não o tempo total da sessão.
O custo humano completo de anotação não foi medido.

Ao terminar, baixe `resultados_teste_<data>.zip` pela última célula e coloque em
`data/retorno_colab/`. O pacote contém resultados e hashes, sem pesos. Nenhuma
avaliação dos checkpoints reais no teste foi executada localmente nesta preparação.

Verificação local com dados artificiais e um BERT mínimo: seis execuções,
inferência por serviço com texto de dois blocos, métricas, limiares fixos,
retomada após interrupção e recusa de artefatos alterados ou incompletos:

```bash
.venv/bin/python -m unittest discover -s tests -p 'test_avaliar_teste.py'
```

## Versionamento

O [.gitignore](.gitignore) exclui ambientes virtuais, cache de modelos, credenciais
locais, logs, checkpoints, pacotes gerados, vetores binários, execuções interrompidas
de embeddings e arquivos auxiliares do LaTeX.

São mantidos o corpus, as partições, as anotações e seus históricos, as seleções,
os conjuntos preparados, as configurações, os metadados de auditoria, os notebooks,
o código e a documentação. Fontes, imagens e PDFs do relatório também são mantidos.
O clone não inclui pesos de modelos, arquivos `.npy` nem o pacote em `dist/`.

Os ZIPs `resultados_colab_*.zip` e `modelos_colab_*.zip` são ignorados. Para
versionar resultados leves, extrair os JSON/JSONL relevantes em
`data/retorno_colab/`, preservando os metadados de execução. Checkpoints continuam
fora do Git e devem permanecer no Drive ou em armazenamento próprio.

## Testes

Com o ambiente local ativado:

```bash
python -m unittest discover -s tests -v
```

Os testes usam dados temporários e, quando necessário, modelos pequenos de teste.
Não executam os seis treinamentos completos do experimento.

## Documentação

- [Definição do projeto](docs/definicao.md)
- [Pipeline](docs/pipeline.md)
- [Manual de anotação atual](docs/manual_anotacao.md)
- [Relatório de extração e análise exploratória](docs/relatorio_extracao.md)
- [Relatório do piloto](docs/relatorio_piloto.md)
- [Relatório da revisão humana](docs/relatorio_revisao_humana.md)
- [Relatório da revisão humana posterior](docs/relatorio_revisao_humana_pos.md)
- [Relatório de anotação do treinamento](docs/relatorio_anotacao_treinamento.md)
- [Relatório de anotação da avaliação](docs/relatorio_anotacao_avaliacao.md)
- [Interpretação dos resultados — etapa 8](docs/interpretacao_resultados.md)
- [Resumo do artigo](docs/resumo_HTTDE.md)
- [Relatório principal — fonte LaTeX](docs/relatorios/relatorio.tex)
- [Relatório principal — PDF](docs/relatorios/relatorio.pdf)
- [Relatório de auxílio de IA — fonte LaTeX](docs/relatorios/relatorio_ia.tex)
- [Relatório de auxílio de IA — PDF](docs/relatorios/relatorio_ia.pdf)

Os documentos em `docs/relatorios/` estão em elaboração; o relatório principal
ainda não inclui resumo, resultados experimentais e conclusão. `IEEEtran.cls` e
`Logo_UnB.png` são dependências locais e devem acompanhar as fontes no repositório.

Para compilar a partir da raiz do projeto:

```bash
latexmk -cd -pdf -interaction=nonstopmode -halt-on-error docs/relatorios/relatorio.tex
latexmk -cd -pdf -interaction=nonstopmode -halt-on-error docs/relatorios/relatorio_ia.tex
```
