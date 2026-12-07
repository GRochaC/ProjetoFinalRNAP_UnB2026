# Seleção de dados para avaliação de linguagem simples

Projeto de comparação entre seleção aleatória e seleção por diversidade semântica para treinar um avaliador de textos de serviços governamentais, com o mesmo orçamento de anotação.

## Organização

```text
trabalho_2/
├── data/
│   ├── brutos/
│   │   └── servicos.jsonl
│   ├── processados/
│   │   ├── servicos_sem_duplicatas.jsonl
│   │   └── analise.jsonl
│   ├── anotacoes/
│   │   └── piloto/            # Amostra, fichas e metadados do sorteio
│   └── particoes/
│       ├── candidatos.jsonl
│       ├── validacao.jsonl
│       ├── teste.jsonl
│       └── divisao.json
├── docs/                     # Definição, pipeline, manual, relatório e artigos
├── scripts/
│   ├── config.py
│   ├── scrapper.py
│   ├── analise_exploratoria.py
│   ├── separar_corpus.py
│   └── preparar_piloto.py
├── tests/
├── requirements.txt
└── README.md
```

- `data/brutos/`: registros originais da coleta, preservados como fonte.
- `data/processados/`: corpus deduplicado e estatísticas por órgão.
- `data/particoes/`: divisão fixa do corpus e seus metadados.
- `data/anotacoes/piloto/`: amostra de candidatos e fichas para o piloto.
- `scripts/`: código de coleta e preparação; configurações em `scripts/config.py`.
- `docs/`: documentação do projeto e referências.
- `tests/`: testes dos scripts.

Os logs de futuras coletas são salvos em `logs/scrapper.log`; a pasta é criada automaticamente na execução. Os caminhos relativos configurados nos scripts partem da raiz do projeto, independentemente do diretório de execução.

## Execução

Na raiz do projeto, com o ambiente virtual e as dependências instaladas:

```bash
source .venv/bin/activate
python -m scripts.scrapper
python -m scripts.analise_exploratoria
python -m scripts.separar_corpus
python -m scripts.preparar_piloto
```

As etapas são executadas separadamente. A coleta recusa sobrescrever uma saída com conteúdo. A análise atualiza os arquivos processados. A separação recusa sobrescrever `data/particoes/`, pois a divisão já realizada deve permanecer fixa.

Os dados e as partições atuais já estão disponíveis; não é necessário repetir essas etapas para consultá-los.

## Piloto de anotação

O piloto sorteia 20 exemplos sem reposição da partição de candidatos, com semente 42 e ordenação prévia por ID. Ele não altera as partições e recusa sobrescrever sua pasta de saída. Os parâmetros e caminhos ficam em `scripts/preparar_piloto.py`, seguindo o padrão do script de separação.

Em `data/anotacoes/piloto/`:

- `amostra.jsonl` preserva os registros de origem completos, incluindo URL, órgão e data da coleta.
- `sorteio.json` registra a semente, o método, os IDs e o hash SHA-256 do arquivo de candidatos.
- `anotacoes.jsonl` contém uma ficha em branco por exemplo, na ordem do sorteio.

Para anotar, editar as fichas seguindo o [manual de anotação](docs/manual_anotacao.md). Ler `titulo` e depois `definicao`, preservando os parágrafos. Preencher os três rótulos com `0` ou `1`, as evidências e justificativas de cada positivo, dúvidas, identificação do anotador e tempo observado em segundos. Para inversão, incluir também `ordem_direta` na evidência. Os campos começam em `null`; isso significa que ainda não foram preenchidos, não um rótulo negativo.

Trocar `status` de `nao_iniciada` para `concluida` ao terminar ou para `pendente_revisao` se uma dúvida impedir a decisão, mantendo o rótulo correspondente em `null`. Registrar problemas de extração nas dúvidas e mantê-los pendentes até correção ou exclusão documentada. Não preencher o tempo com uma estimativa fictícia.

Após a rodada, examinar positivos e negativos por critério, dúvidas e tempos, revisar o manual e reavaliar os exemplos afetados. Com um único anotador, revisar uma parcela em outro momento e registrar essa limitação antes de congelar o protocolo. Os exemplos do piloto continuam identificados como candidatos; não devem ser transferidos para o teste final.

Para executar os testes:

```bash
python -m unittest discover -s tests -v
```

## Embeddings para a seleção (etapa 5)

O modelo fixado é `intfloat/multilingual-e5-small`, revisão
`614241f622f53c4eeff9890bdc4f31cfecc418b3`. As sementes de seleção são 67, 42 e 69,
com orçamento de 50 exemplos por estratégia em cada repetição.

Para usar CPU, instale primeiro o PyTorch correspondente e depois as dependências:

```bash
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
```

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

A execução atual já está concluída: 4.939 vetores de 384 dimensões, seis seleções
de 50 exemplos e uma união de 241 serviços únicos para a etapa de anotação.

Os arquivos existentes não são sobrescritos. Para reproduzir em pastas novas:

```bash
python -m scripts.gerar_embeddings --gerar --saida /tmp/rnap-embeddings
python -m scripts.selecionar_exemplos --embeddings /tmp/rnap-embeddings --saida /tmp/rnap-selecoes
```

Com o modelo já em cache, é possível executar sem rede usando `HF_HUB_OFFLINE=1`.
Após uma interrupção, `embeddings_gerados: false` indica saída incompleta, que não
deve alimentar a seleção. Preserve essa pasta e use uma nova saída para reiniciar.

## Preparação dos treinamentos — incremento 1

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

Nenhum treinamento é executado neste incremento. Modelo, tokenizer, tratamento
de textos longos, hiperparâmetros e sementes de treinamento serão definidos no
próximo. As sementes registradas nas seleções são sementes de seleção.
Os rótulos são de IA, com as adjudicações documentadas nos relatórios.

Saídas existentes são protegidas; use `--saida /tmp/rnap-treino` para reproduzir
em outra pasta. Verificação deste incremento:

```bash
python3 -m unittest discover -s tests -p 'test_preparar_treinamento.py'
```

## BERTimbau e auditoria de entrada — incremento 2

O modelo aceito é `neuralmind/bert-base-portuguese-cased`, revisão
`94d69c95f98f7d5b2a8700c420230ae10def0baa`. A configuração está em
`configs/bertimbau_base_v1.json`. A entrada não recebe o prefixo `query:` usado
anteriormente pelo E5 na seleção. O tokenizer preserva maiúsculas/minúsculas.

```bash
.venv/bin/python -m scripts.auditar_tokenizacao --offline
```

O comando acima reutiliza o tokenizer e a configuração já baixados no cache
local. Em outra máquina, remova `--offline` para baixá-los. Não baixa os pesos.
Use `--saida /tmp/rnap-auditoria` se a saída padrão já existir.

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
`scripts/auditar_tokenizacao.py`, será reutilizado no treinamento.

Na arquitetura definida, o encoder produzirá uma representação `[CLS]` por bloco;
a média ponderada pelos tokens de conteúdo produzirá uma representação por
serviço. Dropout e uma camada linear produzirão três logits. A perda será
calculada por serviço, sem propagar seu rótulo como se cada bloco fosse um
exemplo independente. A divisão pode separar uma construção sintática ou uma
sigla de sua apresentação e não permite atenção entre blocos; a agregação é uma
aproximação, comum às duas estratégias. Nenhum modelo foi treinado neste incremento.

### Execução planejada no Google Colab

O próximo incremento será um notebook de treinamento com GPU, primeiro com um
ensaio curto para verificar memória, tempo e salvamento. Os seis ajustes partirão
do mesmo checkpoint original e usarão a mesma configuração. As sementes de
treinamento, hiperparâmetros, seleção de checkpoint e limiares serão registrados
antes das execuções principais. O teste continuará reservado à avaliação final.

No Colab, selecione um ambiente com GPU em **Ambiente de execução → Alterar tipo
de ambiente de execução** e confirme a disponibilidade com
`torch.cuda.is_available()`. A disponibilidade de GPU varia, e o estado da máquina
virtual é temporário; checkpoints e resultados deverão ser persistidos no Drive
ou baixados. Consulte a [FAQ oficial do Colab](https://research.google.com/colaboratory/faq.html).

Verificações locais deste incremento:

```bash
python3 -m unittest discover -s tests -p 'test_auditar_tokenizacao.py'
```

## Notebook e treinamento no Colab — incremento 3

Abra `notebooks/treinar_colab.ipynb` no Google Colab usando **Arquivo → Fazer upload
de notebook**. Ele substitui a necessidade de preencher manualmente o notebook
vazio. Depois selecione uma GPU e siga as células na ordem.

O pacote de entrada pronto está em `dist/rnap_colab_v1.zip`; envie esse arquivo
quando a célula de upload pedir. Ele contém apenas código necessário,
configurações, os seis treinos e a validação comum. Não inclui cache, credenciais,
anotações históricas ou dados de teste. O notebook valida os hashes do pacote.
Os pesos do BERTimbau são baixados no Colab, na revisão fixada.

Para gerar novamente os artefatos após uma alteração deliberada:

```bash
python3 -m scripts.criar_notebook_colab
python3 -m scripts.empacotar_colab --saida /tmp/rnap_colab_novo.zip
```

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
Os resultados ficam no Drive em `RNAP_trabalho2/bertimbau_v1/`; o notebook guarda
também o ZIP de origem para conferir a identidade do código nas sessões futuras.

Cada execução grava `melhor.pt`, `ultimo.pt`, `execucao.json`, `ambiente.json`,
`pip_freeze.txt`, `historico.json`, `limiares.json`, `previsoes_validacao.jsonl` e
`concluida.json`. `ultimo.pt` inclui otimizador, scheduler e geradores aleatórios.
A retomada usa o último fim de época persistido; uma época interrompida é refeita.
O marcador de conclusão só é gravado após a calibração e a exportação das
previsões de validação. Execuções concluídas são puladas com `--retomar`.

Na retomada, mudanças de configuração, arquivos, versões, dispositivo ou modelo
da GPU são recusadas: nesse caso, use outra pasta para uma nova série. O controle
de sementes e os algoritmos determinísticos não prometem igualdade entre
ambientes diferentes. Não treine apenas uma das estratégias com uma configuração
alterada. Se o ensaio falhar, traga o erro antes das execuções principais.

A célula 8 baixa `resultados_colab_<data>.zip`, leve e suficiente para analisarmos
curvas, limiares e previsões de validação. Salve-o localmente em
`data/retorno_colab/` e informe o caminho no chat. A célula 9 gera opcionalmente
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
```

## Documentação

- [Definição do projeto](docs/definicao.md)
- [Pipeline](docs/pipeline.md)
- [Manual de anotação](docs/manual_anotacao.md)
- [Relatório de extração e análise exploratória](docs/relatorio_extracao.md)
- [Resumo do artigo](docs/resumo_HTTDE.md)
