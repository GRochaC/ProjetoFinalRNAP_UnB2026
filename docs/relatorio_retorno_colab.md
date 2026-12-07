# Conferência do retorno do Colab

Data: 7 de dezembro de 2026.

**Resultado: seis execuções concluídas e retorno leve aprovado.** A etapa de treinamento está concluída; a avaliação no teste continua pendente.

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

## Próximo passo

Preparar a inferência dos seis melhores checkpoints nos 200 serviços de teste, mantendo os limiares já fixados pela validação. Os checkpoints preservados no Drive permitem executar essa etapa no Colab sem novos treinamentos. Exportar probabilidades, previsões e métricas por execução para a comparação pareada das estratégias.

## Reprodução

```bash
python3 -m scripts.verificar_retorno_colab data/retorno_colab/resultados_colab_20261207T205410631592Z.zip
```

Detalhes e métricas por critério: `data/retorno_colab/verificacao_resultados.json`.
