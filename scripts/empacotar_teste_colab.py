"""Gera pacote separado de avaliação e notebook; preserva o pacote de treino."""

import argparse
import hashlib
import json
import tempfile
import zipfile
from pathlib import Path

from scripts.config import RAIZ_PROJETO
from scripts.empacotar_colab import empacotar as empacotar_treino


def empacotar(saida, raiz=RAIZ_PROJETO):
    raiz, saida = Path(raiz), Path(saida)
    with tempfile.TemporaryDirectory() as temp:
        treino_zip = Path(temp) / "treino.zip"
        empacotar_treino(treino_zip, raiz)
        with zipfile.ZipFile(treino_zip) as z:
            conteudos = {n: z.read(n) for n in z.namelist() if n != "pacote_manifesto.json"}
    dados = "data/avaliacao/preparado_v1/"
    manifesto = json.loads((raiz / dados / "manifesto.json").read_text())
    conteudo = (raiz / dados / "teste.jsonl").read_bytes()
    if hashlib.sha256(conteudo).hexdigest() != manifesto["arquivos"]["teste.jsonl"]["sha256"]:
        raise ValueError("Teste alterado")
    if hashlib.sha256(conteudos["data/treinamento/preparado_v1/manifesto.json"]).hexdigest() != manifesto["manifesto_treinamento_sha256"]:
        raise ValueError("Manifesto de treinamento divergente")
    conteudos[dados + "teste.jsonl"] = conteudo
    for nome in (dados + "manifesto.json", "scripts/avaliar_teste.py"):
        conteudos[nome] = (raiz / nome).read_bytes()
    hashes = {nome: hashlib.sha256(b).hexdigest() for nome, b in conteudos.items()}
    saida.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(saida, "x", compression=zipfile.ZIP_DEFLATED) as z:
        for nome, b in conteudos.items():
            z.writestr(nome, b)
        z.writestr("pacote_manifesto.json", json.dumps({"etapa": "avaliacao_teste_v1",
                      "arquivos_sha256": hashes, "inclui_teste": True, "inclui_pesos": False}, indent=2))
    return {"arquivo": str(saida), "bytes": saida.stat().st_size,
            "sha256": hashlib.sha256(saida.read_bytes()).hexdigest()}


def criar_notebook(destino):
    cells = []

    def md(s):
        cells.append({"cell_type": "markdown", "metadata": {}, "source": s.splitlines(keepends=True)})

    def code(s):
        cells.append({"cell_type": "code", "metadata": {}, "execution_count": None,
                      "outputs": [], "source": s.strip().splitlines(keepends=True)})

    md("""# RNAP — etapa 7: avaliação final no teste

Use este notebook **depois de terminar os seis treinamentos e conferir o ZIP leve
da etapa 6 no projeto local**. Pode usar a mesma sessão, após a célula de treino
terminar, ou uma nova sessão com CPU. Não execute em paralelo ao treinamento.

Este pacote é separado: usa `/content/rnap_avaliacao` e não substitui a pasta do
treinamento nem seus checkpoints. As três repetições já são as sementes 67, 42 e 69.
Não selecionar novos checkpoints ou ajustar limiares após examinar o teste.

## 1. Preparar o ambiente
No menu **Ambiente de execução → Alterar tipo de ambiente de execução**, selecione
**Nenhum** em acelerador de hardware. Este notebook usa CPU por padrão, inclusive
quando a cota de GPU estiver esgotada. Os modelos serão lidos diretamente do Drive.
A inferência em CPU será mais lenta; o tempo será registrado por execução.
Os comandos de avaliação rodam em processos novos, usando os arquivos do pacote.
Para usar GPU quando disponível, altere `USAR_GPU` para `True` antes de começar.
""")
    code("""
import os
import sys
import subprocess
from pathlib import Path
os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
os.environ['USE_TF'] = '0'
os.environ['USE_FLAX'] = '0'
assert sys.version_info >= (3, 11)
subprocess.run([sys.executable, '-m', 'pip', 'install', 'transformers==5.26.0'], check=True)
import torch
from packaging.version import Version
assert Version(torch.__version__.split('+')[0]) >= Version('2.6')
USAR_GPU = False
if USAR_GPU:
    assert torch.cuda.is_available(), 'GPU indisponível; mantenha USAR_GPU = False para CPU.'
print('PyTorch:', torch.__version__)
print('Dispositivo:', torch.cuda.get_device_name(0) if USAR_GPU else 'CPU')
""")
    md("## 2. Enviar `rnap_teste_colab_v1.zip`\nO pacote inclui o teste congelado e o código; os modelos serão lidos do Drive.")
    code("""
from google.colab import files
import hashlib
import io
import json
import zipfile
upload = files.upload()
assert len(upload) == 1, 'Envie somente rnap_teste_colab_v1.zip.'
_, bytes_pacote = next(iter(upload.items()))
RAIZ_AVALIACAO = Path('/content/rnap_avaliacao')
with zipfile.ZipFile(io.BytesIO(bytes_pacote)) as z:
    manifesto = json.loads(z.read('pacote_manifesto.json'))
    assert manifesto['etapa'] == 'avaliacao_teste_v1' and manifesto['inclui_teste'] is True
    esperados = set(manifesto['arquivos_sha256']) | {'pacote_manifesto.json'}
    assert len(z.namelist()) == len(esperados) and set(z.namelist()) == esperados
    for nome in esperados:
        p = Path(nome)
        assert not p.is_absolute() and '..' not in p.parts
    for nome, digest in manifesto['arquivos_sha256'].items():
        assert hashlib.sha256(z.read(nome)).hexdigest() == digest, nome
    RAIZ_AVALIACAO.mkdir(parents=True, exist_ok=True)
    z.extractall(RAIZ_AVALIACAO)
print('Pacote validado:', hashlib.sha256(bytes_pacote).hexdigest())
""")
    md("""## 3. Montar o Drive e conferir todas as execuções
O script exige os seis `concluida.json`, os checkpoints íntegros e a mesma
configuração, dados e código do treinamento. Confere a escolha da época e dos
limiares usando exclusivamente os registros de validação. Esta célula não faz
inferência no teste. Se houver divergência, traga a mensagem ao projeto local.
""")
    code("""
from google.colab import drive
drive.mount('/content/drive')
TREINAMENTOS = Path('/content/drive/MyDrive/RNAP_trabalho2/bertimbau_v1')
AVALIACAO = Path('/content/drive/MyDrive/RNAP_trabalho2') / ('teste_v1' if USAR_GPU else 'teste_cpu_v1')
comando = [sys.executable, '-m', 'scripts.avaliar_teste', '--resultados', str(TREINAMENTOS)]
if not USAR_GPU:
    comando.append('--cpu')
subprocess.run(comando + ['--conferir'], cwd=RAIZ_AVALIACAO, check=True)
""")
    md("""## 4. Avaliar os seis modelos
Execute depois de conferir os resultados de validação e encerrar as escolhas da
etapa 6. Os limiares salvos serão aplicados sem alteração. O processamento de
textos longos é o mesmo do treinamento, sem truncamento nem sobreposição.

A saída em CPU fica em `Meu Drive/RNAP_trabalho2/teste_cpu_v1` (em GPU,
`teste_v1`). Use o mesmo dispositivo nas seis avaliações. Os modelos e limiares
treinados em GPU são preservados; CPU/GPU podem produzir pequenas diferenças
numéricas. O dispositivo e as versões ficam registrados no protocolo.
Uma interrupção permite
reexecutar esta célula: resultados completos são reutilizados somente quando o
protocolo permanece igual. Nenhum checkpoint de treinamento é alterado.
""")
    code("""
subprocess.run(comando + ['--saida', str(AVALIACAO)], cwd=RAIZ_AVALIACAO, check=True)
comparacao = json.loads((AVALIACAO / 'comparacao.json').read_text())
print(json.dumps(comparacao, ensure_ascii=False, indent=2))
""")
    md("""## 5. Baixar os resultados
Coloque o ZIP em `data/retorno_colab/` no projeto local. Contém probabilidades e
predições por ID, métricas por critério, diferenças pareadas e protocolo com
hashes. Não inclui pesos. O desvio padrão é amostral entre três sementes; não é
um intervalo de confiança. Rótulos de IA e possível similaridade entre páginas
continuam sendo limitações. Os tempos do loop não medem o custo humano completo.
""")
    code("""
from datetime import datetime, timezone
assert (AVALIACAO / 'comparacao.json').exists(), 'Conclua a avaliação primeiro.'
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
ZIP_TESTE = AVALIACAO.parent / f'resultados_teste_{stamp}.zip'
arquivos = ['protocolo.json', 'comparacao.json', 'metricas.csv']
for semente in (67, 42, 69):
    for estrategia in ('aleatorio', 'diversidade'):
        arquivos.extend(f'semente_{semente}/{estrategia}/{n}' for n in ('resultado.json', 'previsoes_teste.jsonl'))
with zipfile.ZipFile(ZIP_TESTE, 'x', compression=zipfile.ZIP_DEFLATED) as z:
    hashes = {}
    for nome in arquivos:
        b = (AVALIACAO / nome).read_bytes()
        hashes[nome] = hashlib.sha256(b).hexdigest()
        z.writestr(nome, b)
    z.writestr('exportacao_manifesto.json', json.dumps({'arquivos_sha256': hashes}, indent=2))
print('Resultados persistidos:', ZIP_TESTE)
files.download(str(ZIP_TESTE))
""")
    notebook = {"cells": cells, "metadata": {"colab": {"name": "avaliar_teste_colab.ipynb"},
                "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                "language_info": {"name": "python"}}, "nbformat": 4, "nbformat_minor": 4}
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return notebook


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=RAIZ_PROJETO / "dist/rnap_teste_colab_v1.zip")
    args = parser.parse_args()
    criar_notebook(RAIZ_PROJETO / "notebooks/avaliar_teste_colab.ipynb")
    print(json.dumps(empacotar(args.saida), indent=2))
