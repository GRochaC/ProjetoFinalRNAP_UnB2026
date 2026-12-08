# Seleção de dados para avaliação de linguagem simples

Trabalho final da disciplina **Redes Neurais e Aprendizado Profundo — UnB, 2026/2**.
O projeto compara seleção aleatória e seleção por diversidade semântica para escolher dados de treinamento de um avaliador de textos de serviços governamentais.

O avaliador usa **BERTimbau Base** para identificar três problemas: termo técnico sem explicação, sigla sem apresentação prévia e inversão da ordem direta. A seleção por diversidade usa embeddings do **Multilingual E5 Small** e agrupamento com **KMeans**.

O experimento foi concluído com 5.339 serviços, 50 exemplos de treinamento por estratégia e três sementes. No teste comum de 200 serviços, o macro-F1 médio foi **0,6227 para aleatório** e **0,6550 para diversidade**. O ganho de 3,22 pontos percentuais é descritivo, sem demonstração de significância estatística. Os rótulos foram produzidos por IA com adjudicações humanas documentadas.

## Dependências

- Python 3.12 para reproduzir o ambiente local.
- PyTorch, Transformers, Sentence Transformers, scikit-learn e Beautiful Soup.
- Google Colab com GPU e Google Drive para o treinamento pelos notebooks.
- LaTeX com `latexmk`, somente para compilar os relatórios.

Na raiz do projeto, criar e ativar o ambiente virtual:

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install torch==2.15.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt -r requirements-colab.txt
```

Esses comandos configuram o ambiente local de CPU. No Colab, seguir a instalação do notebook, que mantém o PyTorch com CUDA do ambiente. Os modelos são baixados na primeira utilização.

## Pastas

| Pasta | Conteúdo |
|---|---|
| `configs/` | Configurações do BERTimbau e hiperparâmetros de treinamento. |
| `scripts/` | Código de coleta, preparação, seleção, treinamento, avaliação e verificações. |
| `notebooks/` | Execução guiada de treinamento e avaliação no Colab. |
| `tests/` | Testes automatizados dos scripts. |
| `prompts/` | Instruções usadas na anotação assistida por IA. |
| `docs/` | Pipeline, manual de anotação, referências e relatórios das etapas. |
| `docs/relatorios/` | Artigo final e relatório de auxílio de IA, em LaTeX e PDF. |
| `data/brutos/` | Serviços coletados do gov.br. |
| `data/processados/` | Corpus deduplicado e estatísticas por órgão. |
| `data/particoes/` | Candidatos, validação, teste e metadados da divisão. |
| `data/anotacoes/` | Rótulos, evidências, revisões e histórico das anotações. |
| `data/embeddings/` | Metadados e vetores usados na seleção semântica. |
| `data/selecoes/` | Exemplos selecionados por estratégia e semente. |
| `data/treinamento/` | Dados preparados para treino e validação e auditoria de tokenização. |
| `data/avaliacao/` | Dados preparados para a avaliação final no teste. |
| `data/retorno_colab/` | Retornos das execuções e resumos de verificação. |
| `data/analise_erros/` | Arquivos locais de apoio à análise de exemplos. |

As pastas locais `.venv/`, `.cache/`, `dist/` e `logs/` guardam, respectivamente, ambiente Python, cache dos modelos, pacotes gerados e logs. Elas são ignoradas pelo Git, assim como checkpoints, vetores binários, ZIPs de resultados e temporários. O repositório mantém código, dados textuais, anotações, configurações e resumos de resultados.

## Como executar

Executar os comandos a partir da raiz do projeto, com o ambiente virtual ativado. O corpus, as anotações e os conjuntos preparados já estão disponíveis; não é necessário refazer todas as etapas para consultar o trabalho.

Vários scripts recusam sobrescrever saídas existentes. Quando houver a opção `--saida`, escolher uma pasta ou arquivo novo para outra execução.

### 1. Coleta e preparação

Para realizar uma nova coleta, revisar primeiro `scripts/config.py`:

```bash
python -m scripts.scrapper
python -m scripts.analise_exploratoria
python -m scripts.separar_corpus
```

Os comandos coletam os serviços, removem duplicatas, calculam estatísticas e dividem o corpus em candidatos, validação e teste. A divisão existente é preservada pelo script.

### 2. Seleção e anotações

Para reproduzir a seleção em pastas novas:

```bash
python -m scripts.gerar_embeddings --gerar --saida /tmp/rnap-embeddings
python -m scripts.selecionar_exemplos --embeddings /tmp/rnap-embeddings --saida /tmp/rnap-selecoes
```

As anotações seguem o [manual](docs/manual_anotacao.md). Para conferir as fichas existentes:

```bash
python -m scripts.verificar_anotacoes_treinamento
python -m scripts.verificar_anotacoes_avaliacao
```

`scripts/preparar_piloto.py` está configurado para sortear cinco exemplos do piloto para revisão; não recria o piloto original de 20 exemplos.

### 3. Treinamento no Colab

Os conjuntos rotulados já estão em `data/treinamento/preparado_v1/`. Para reconstruí-los em outra pasta, usar `python -m scripts.preparar_treinamento --saida /tmp/rnap-treino`.

Para gerar o pacote de uma nova série de treinamentos:

```bash
python -m scripts.empacotar_colab
```

Abrir [treinar_colab.ipynb](notebooks/treinar_colab.ipynb) no Colab, selecionar GPU e enviar `dist/rnap_colab_v2.zip` quando solicitado. Executar as células na ordem: ensaio, seis treinamentos e exportação dos resultados.

O notebook atual salva o trabalho localmente e mantém snapshots verificados no Drive em `RNAP_trabalho2/bertimbau_v2/`. Seguir as orientações de armazenamento do notebook, que recomenda 25 GB livres no Drive. O experimento apresentado no artigo foi executado na série `bertimbau_v1/`.

### 4. Avaliação no teste

Os dados de teste já estão em `data/avaliacao/preparado_v1/`. Para reconstruí-los em outra pasta, usar `python -m scripts.preparar_teste --saida /tmp/rnap-teste`.

```bash
python -m scripts.empacotar_teste_colab
```

Abrir [avaliar_teste_colab.ipynb](notebooks/avaliar_teste_colab.ipynb) e enviar `dist/rnap_teste_colab_v1.zip`. O notebook lê os melhores checkpoints do Drive, confere sua integridade e aplica os limiares escolhidos na validação, sem reajuste no teste.

A avaliação usa CPU por padrão; para GPU, definir `USAR_GPU = True`. Para avaliar uma nova série v2, ajustar também `TREINAMENTOS` e a pasta de saída no notebook. Os checkpoints não estão incluídos no repositório.

Ao terminar, baixar os resultados e guardá-los em `data/retorno_colab/`. Os resumos conferidos do experimento estão em `verificacao_resultados.json` e `verificacao_teste.json`, nessa pasta.

## Testes

```bash
python -m unittest discover -s tests -v
```

Os testes usam arquivos temporários e modelos pequenos quando necessário; não executam os treinamentos completos do experimento.

## Relatórios e documentação

- [Artigo final — PDF](docs/relatorios/relatorio.pdf) e [fonte LaTeX](docs/relatorios/relatorio.tex).
- [Relatório de auxílio de IA — PDF](docs/relatorios/relatorio_ia.pdf) e [fonte LaTeX](docs/relatorios/relatorio_ia.tex).
- [Pipeline do projeto](docs/pipeline.md).
- [Manual de anotação](docs/manual_anotacao.md).
- [Interpretação dos resultados](docs/interpretacao_resultados.md).
- [Conferência do retorno do Colab](docs/relatorio_retorno_colab.md).

Para compilar os relatórios:

```bash
latexmk -cd -pdf -interaction=nonstopmode -halt-on-error docs/relatorios/relatorio.tex
latexmk -cd -pdf -interaction=nonstopmode -halt-on-error docs/relatorios/relatorio_ia.tex
```
