# Relatório da etapa 6 — treinamento e conferência do retorno do Colab

Data: 7 de dezembro de 2026.

**Resultado: seis execuções concluídas e retorno leve aprovado.** A etapa de treinamento está concluída. Atualização: a avaliação no teste também foi concluída e conferida localmente; a [interpretação da etapa 8](interpretacao_resultados.md) consolida os resultados finais, custos e limitações. As métricas deste relatório são de validação.

## Arquivo recebido e integridade

- Origem: `data/retorno_colab/resultados_colab_20261207T205410631592Z.zip`.
- SHA-256: `db89ea0d953ebc9feeba45d45f57465db56289e27e1184d046adba13b62d2367`.
- ZIP com 43 arquivos, CRC válido, sem duplicatas, sem arquivos extras e com todos os hashes do manifesto conferidos.
- Seis execuções principais, sem faltantes: duas estratégias para cada semente 67, 42 e 69.
- Configurações e hashes de código, fontes e manifesto correspondem aos arquivos locais. Cada execução usa 50 serviços de treino e a mesma validação de 200 serviços.
- Mesmo ambiente registrado nas seis execuções: Tesla T4, CUDA 13.0, Python 3.13.16. Versões completas estão no JSON de verificação.

## Validação recalculada

Foram conferidos os 200 IDs e rótulos de cada execução contra a validação local, a ordem das previsões, as probabilidades finitas e os rótulos previstos. Precisão, revocação, F1 e macro-F1 foram recalculados tanto com limiar 0,5 quanto com os limiares ajustados. A busca na grade, os desempates dos limiares, a escolha do checkpoint e a parada antecipada seguem as regras fixadas.

| Semente | Estratégia | Época escolhida | Épocas executadas | Macro-F1 ajustado na validação |
|---|---|---:|---:|---:|
| 67 | aleatorio | 11 | 15 | 0.7017 |
| 67 | diversidade | 8 | 12 | 0.6958 |
| 42 | aleatorio | 8 | 12 | 0.6845 |
| 42 | diversidade | 8 | 12 | 0.7084 |
| 69 | aleatorio | 7 | 11 | 0.6799 |
| 69 | diversidade | 12 | 16 | 0.6853 |

| Estratégia | Média do macro-F1 | Desvio padrão amostral (3 repetições) |
|---|---:|---:|
| aleatorio | 0.6887 | 0.0115 |
| diversidade | 0.6965 | 0.0115 |

A diferença média na validação é +0.0078, aproximadamente 0.78 ponto percentual a favor de diversidade. A diversidade fica abaixo na semente 67 e acima nas sementes 42 e 69. **Esses resultados são de validação, usada para selecionar o checkpoint e ajustar limiares. Não permitem concluir superioridade no teste nem significância estatística.**

## Recuperação, tempos e limites

- A execução 69/diversidade terminou com 16 épocas e escolheu o checkpoint da época 12; o modelo final escolhido não é o da última época. O histórico retornado é contínuo, da época 1 à 16.
- A recuperação usou disco local para concluir a última execução. Os tempos variam muito entre execuções e incluem validação e salvamentos; não devem ser apresentados como tempo puro de cálculo nem como custo humano de anotação. A observação de 2 h 24 min da célula era parcial.
- O ZIP leve não contém os arquivos físicos dos checkpoints. Seus hashes estão declarados nos resumos e foram conferidos pelo exportador no Colab, mas os pesos não foram carregados nem verificados fisicamente nesta conferência local.
- A conferência estrutural e numérica não certifica a correção linguística dos rótulos, produzidos por IA com adjudicações humanas documentadas.
- Não foi acessado o conjunto de teste nesta conferência. Permanecem as limitações de anotação por IA, amostras pequenas e possível similaridade entre páginas de partições diferentes.

## Encaminhamento concluído

Os seis melhores checkpoints foram avaliados nos 200 serviços de teste em CPU, com os limiares fixados pela validação, sem novos treinamentos. O retorno foi conferido em `data/retorno_colab/verificacao_teste.json`. A comparação pareada e sua interpretação estão registradas no pipeline e no relatório da etapa 8. A melhoria de salvamento abaixo não substitui o experimento concluído.

## Melhoria de salvamento para futuras execuções

O incidente da semente 69/diversidade ocorreu em `os.replace` ao renomear
`ultimo.pt.tmp` no Drive. O log comprova a falha nessa operação, mas não sua
causa subjacente; não se classifica o incidente como aleatório. A recuperação
no disco local concluiu o treinamento e preservou a validade do retorno conferido.

Para novas séries, foi implementado `scripts/treinar_colab_seguro.py`, com
`scripts/persistir_checkpoints.py`. O loop numérico original e sua configuração
permanecem idênticos aos registrados nos seis contratos. O novo ponto de entrada
acompanha o fim de cada época e copia os checkpoints locais para uma geração
nova no Drive, sem rename remoto. Os arquivos são lidos novamente e conferidos
por SHA-256; o manifesto do snapshot é escrito por último. Uma sincronização
incompleta não substitui o snapshot anterior.

O sistema mantém duas gerações durante o treino e uma após publicar o resultado
final conferido, além do melhor modelo e metadados nos caminhos usuais. Na
retomada, restaura o snapshot íntegro mais recente ou o anterior. Após três
tentativas de sincronização sem sucesso, interrompe com os arquivos locais
preservados e pede para manter a sessão aberta. Se a máquina virtual for perdida,
o trabalho posterior à última cópia confirmada pode precisar ser refeito.

O notebook `notebooks/treinar_colab.ipynb` agora usa `dist/rnap_colab_v2.zip`,
`/content/rnap_projeto_v2`, `/content/rnap_trabalho_v2` e a pasta nova do Drive
`RNAP_trabalho2/bertimbau_v2`. O pacote e os modelos v1 do experimento concluído
permanecem preservados. A avaliação atual continua usando os checkpoints v1.
`salvamento.json` registra a nova política e seus hashes de código nos retornos
futuros, sem modificar o ZIP já recebido ou as métricas desta rodada.

Foi incluído aviso destacado para conferir a cota real do Drive antes de começar
e reservar **ao menos 25 GB livres**, além dos arquivos já existentes. A estimativa
é de cerca de 15 GB ao fim de uma nova série, pico perto de 19 GB em sincronizações
e mais 2,6 GB para o ZIP opcional dos modelos. Cópias com falha e lixeira podem
aumentar o consumo. O fluxo verifica também pelo menos 8 GB livres no disco local;
esse espaço é diferente da memória RAM/GPU e da cota da conta Google.

A nova persistência foi verificada com falhas de cópia simuladas, recuperação de
snapshot anterior após corrupção, retenção de gerações, falha antes da publicação
final e retomada após perda da sessão. Em um BERT mínimo de teste, a execução
com a nova persistência e a execução do loop original produziram as mesmas
previsões de validação; a restauração de uma época persistida também manteve esse
resultado. Esses testes locais não reproduzem todas as condições do Drive real:
o novo fluxo ainda requer um ensaio em GPU/Drive em uma execução futura.

## Reprodução

```bash
python3 -m scripts.verificar_retorno_colab data/retorno_colab/resultados_colab_20261207T205410631592Z.zip
```

Detalhes e métricas por critério: `data/retorno_colab/verificacao_resultados.json`.
