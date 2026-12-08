"""Gera o notebook de execução guiada sem dados ou saídas embutidas."""

import json
from pathlib import Path

from scripts.config import RAIZ_PROJETO


def criar_notebook(destino):
    celulas = []

    def markdown(texto):
        celulas.append({"cell_type": "markdown", "metadata": {}, "source": texto.splitlines(keepends=True)})

    def codigo(texto):
        celulas.append({"cell_type": "code", "metadata": {}, "execution_count": None,
                        "outputs": [], "source": texto.strip().splitlines(keepends=True)})

    markdown("""# RNAP — treinamento do BERTimbau no Colab

Execute de cima para baixo. Primeiro fazemos **um ensaio de uma época com oito
serviços**; depois vêm os seis treinamentos completos, independentes do ensaio.
O pacote contém treino e validação. O teste fica para uma etapa posterior.

Antes de começar: **Ambiente de execução → Alterar tipo de ambiente de execução → GPU**.
Este notebook baixa os pesos do modelo e usa seu Google Drive para persistir
checkpoints. A montagem do Drive pedirá autorização na interface do Google.
**AVISO DE ARMAZENAMENTO:** confira o espaço livre na sua conta pela interface do
Google Drive antes de começar. Reserve **pelo menos 25 GB livres para esta nova
série**, além de arquivos e treinamentos já existentes. Os seis melhores modelos
ocupam cerca de 2,6 GB; cada checkpoint completo de retomada ocupa cerca de
1,3 GB. A política de snapshots abaixo pode ocupar cerca de 15 GB ao final,
com pico próximo de 19 GB, antes da exportação opcional dos modelos (mais 2,6 GB).
As estimativas não incluem outras pastas, cópias com falha ou itens na lixeira.
Disco do Drive, disco local e memória RAM/GPU são recursos diferentes; o espaço
livre informado pelo sistema de arquivos montado não confirma a cota da conta.

Esta versão é para **novos treinamentos**. Não substitua o pacote, a pasta ou o
notebook da avaliação de teste que já estiver executando. O experimento anterior
permanece em `bertimbau_v1`; esta versão usa uma pasta nova, `bertimbau_v2`.

## 1. Instalar a biblioteca de modelos
O PyTorch com CUDA do Colab é preservado. Se já importou Transformers nesta sessão,
reinicie o ambiente após esta célula e retome daqui.
""")
    codigo("""
import subprocess
import sys
assert sys.version_info >= (3, 11), 'Use um ambiente Python 3.11 ou mais recente.'
subprocess.run([sys.executable, '-m', 'pip', 'install', 'transformers==5.26.0'], check=True)
if 'transformers' in sys.modules:
    raise RuntimeError('Reinicie a sessão e execute novamente desde a célula 1 antes de continuar.')
""")
    markdown("## 2. Conferir a GPU\nEsta célula deve mostrar `CUDA disponível: True`.")
    codigo("""
import os
os.environ['CUBLAS_WORKSPACE_CONFIG'] = ':4096:8'
os.environ['USE_TF'] = '0'
os.environ['USE_FLAX'] = '0'
import torch
from packaging.version import Version
assert Version(torch.__version__.split('+')[0]) >= Version('2.6'), 'Atualize o ambiente do Colab: PyTorch >=2.6 é necessário.'
print('PyTorch:', torch.__version__)
print('CUDA disponível:', torch.cuda.is_available())
assert torch.cuda.is_available(), 'Selecione uma GPU no tipo de ambiente de execução.'
print('GPU:', torch.cuda.get_device_name(0))
print('Memória GPU (GB):', round(torch.cuda.get_device_properties(0).total_memory / 1e9, 2))
""")
    markdown("""## 3. Enviar o pacote do projeto
Selecione somente **rnap_colab_v2.zip**, fornecido junto com este notebook.
O código confere os hashes antes de extrair os arquivos. Em uma sessão nova,
envie o mesmo pacote para retomar treinamentos existentes.
""")
    codigo("""
from google.colab import files
from pathlib import Path
import hashlib
import io
import json
import zipfile

upload = files.upload()
assert len(upload) == 1, 'Envie somente rnap_colab_v2.zip.'
nome_upload, bytes_pacote = next(iter(upload.items()))
RAIZ = Path('/content/rnap_projeto_v2')
RAIZ.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(io.BytesIO(bytes_pacote)) as z:
    manifesto = json.loads(z.read('pacote_manifesto.json'))
    esperados = set(manifesto['arquivos_sha256']) | {'pacote_manifesto.json'}
    assert len(z.namelist()) == len(esperados) and set(z.namelist()) == esperados
    assert manifesto['inclui_teste'] is False
    for nome in esperados:
        relativo = Path(nome)
        assert not relativo.is_absolute() and '..' not in relativo.parts
    for nome, digest in manifesto['arquivos_sha256'].items():
        assert hashlib.sha256(z.read(nome)).hexdigest() == digest, nome
    z.extractall(RAIZ)
PACOTE_SHA = hashlib.sha256(bytes_pacote).hexdigest()
print('Pacote validado:', PACOTE_SHA)
os.chdir(RAIZ)
""")
    markdown("""## 4. Persistir no Google Drive
Os resultados serão gravados em `Meu Drive/RNAP_trabalho2/bertimbau_v2`.
Se mudar código ou configuração, use outra pasta para uma nova série experimental.
Não troque configurações entre as duas estratégias.

**Confira agora a cota real na interface do Drive: recomenda-se 25 GB livres.**
Se não houver espaço, libere-o ou aumente a cota antes de iniciar. O código mantém
duas épocas verificadas durante o treino e uma após concluir, além dos resultados
finais. Isso permite recuperar a versão anterior se uma cópia falhar.
""")
    codigo("""
from google.colab import drive
drive.mount('/content/drive')
RESULTADOS = Path('/content/drive/MyDrive/RNAP_trabalho2/bertimbau_v2')
TRABALHO = Path('/content/rnap_trabalho_v2')
RESULTADOS.mkdir(parents=True, exist_ok=True)
origem = RESULTADOS / 'pacote_origem.zip'
if origem.exists():
    assert hashlib.sha256(origem.read_bytes()).hexdigest() == PACOTE_SHA, 'Pacote diferente: use outra pasta de resultados.'
else:
    origem.write_bytes(bytes_pacote)
print('Resultados persistidos em:', RESULTADOS)
print('AVISO: confira na interface do Drive pelo menos 25 GB livres para esta série.')
print('Treinamento e escritas atômicas ocorrerão no disco local:', TRABALHO)
""")
    markdown("""## 5. Conferir a configuração fixada
50 serviços por treino; validação comum com 200. BERTimbau completo será ajustado,
com batch de dois serviços e acumulação de quatro lotes (batch efetivo de oito,
exceto a última janela). Máximo de 20 épocas; parada após quatro épocas sem
melhora mínima de 0,0001 na perda de validação. Aprendizado inicial 2e-5, AdamW,
warmup de 10% dos passos e decaimento linear; precisão float32.

O checkpoint é escolhido pela perda. Só depois disso os limiares de classificação
são ajustados, por critério, na validação. Métricas de validação ajustadas são
descritivas de ajuste, não resultados de teste. Os rótulos foram produzidos por IA.
""")
    codigo("""
config = json.loads((RAIZ / 'configs/treinamento_colab_v1.json').read_text())
modelo_config = json.loads((RAIZ / config['modelo_config']).read_text())
print(json.dumps({'modelo': modelo_config, 'treinamento': config}, ensure_ascii=False, indent=2))

def rodar(semente, estrategia, modo):
    comando = [sys.executable, '-m', 'scripts.treinar_colab_seguro', '--resultados', str(RESULTADOS),
               '--local', str(TRABALHO), '--semente', str(semente), '--estrategia', estrategia, '--modo', modo]
    with subprocess.Popen(comando, cwd=RAIZ, stdout=subprocess.PIPE,
                          stderr=subprocess.STDOUT, text=True, bufsize=1) as processo:
        for linha in processo.stdout:
            print(linha, end='', flush=True)
        retorno = processo.wait()
    if retorno:
        raise RuntimeError('Execução interrompida. Leia o erro acima e preserve a sessão e o disco local; repita após corrigir a causa.')
""")
    markdown("""## 6. Executar o ensaio curto
Esta célula baixa o BERTimbau na primeira execução. O ensaio fica em `ensaio/`,
separado dos treinamentos principais; seus pesos nunca serão reutilizados neles.
Os checkpoints são escritos no disco local. Ao fim de cada época, uma cópia
versionada é enviada ao Drive e lida novamente para conferir seus hashes; o
marcador de snapshot é escrito por último. Uma falha não substitui a cópia anterior.
Após três tentativas sem sucesso, a execução para e preserva os arquivos locais:
**não encerre a sessão nesse caso**. Corrija espaço/conexão e repita a célula.

Se a sessão cair, execute novamente as células anteriores e esta: o código restaura
o snapshot íntegro mais recente do Drive (ou o anterior se houver corrupção).
O trabalho após a última sincronização confirmada poderá precisar ser refeito.
Se a GPU ou as versões mudarem, a retomada será
recusada para evitar misturar ambientes; nesse caso, faça uma nova série em outra pasta.
""")
    codigo("""
rodar(67, 'aleatorio', 'ensaio')
ensaio = json.loads((RESULTADOS / 'ensaio/semente_67/aleatorio/concluida.json').read_text())
print('Ensaio concluído; treino/validação:', ensaio['treino_servicos'], ensaio['validacao_servicos'])
print('Tempo do loop (s):', round(ensaio['tempo_treino_validacao_segundos'], 1))
print('Pico de memória GPU (GB):', round(ensaio['pico_memoria_gpu_bytes_segmento_atual'] / 1e9, 2))
print('O tempo acima não inclui download e carregamento do modelo.')
""")
    markdown("""## 7. Executar os seis treinamentos
**Continue somente se o ensaio terminou sem erros e os checkpoints apareceram no Drive.**
É possível executar os pares em sessões separadas. A célula pula execuções já
concluídas e retoma as interrompidas a partir do último snapshot íntegro do Drive
ou do progresso local, se a sessão continuar ativa.
A época interrompida será refeita. Não use os pesos do ensaio para inicialização.

Os pares usam sementes de treinamento 67, 42 e 69, respectivamente. Cada
treinamento começa do mesmo checkpoint BERTimbau original, com inicialização
reprodutível da camada de classificação dentro do par.
""")
    codigo("""
assert (RESULTADOS / 'ensaio/semente_67/aleatorio/concluida.json').exists(), 'Conclua o ensaio primeiro.'
for semente in (67, 42, 69):
    for estrategia in ('aleatorio', 'diversidade'):
        print(f'Iniciando {semente} / {estrategia}', flush=True)
        rodar(semente, estrategia, 'principal')
print('Os seis treinamentos terminaram e seus resultados foram conferidos no Drive.')
""")
    markdown("""## 8. Conferir as conclusões e baixar os resultados leves
Baixe **resultados_colab.zip** e coloque-o no projeto local em `data/retorno_colab/`.
Avise no chat que o arquivo está lá. Ele contém configurações, versões, históricos,
limiares e probabilidades de validação por serviço. A análise final no teste será
preparada no projeto local após conferir esses resultados.

Para trazer somente execuções já concluídas durante uma rodada ainda incompleta,
adicione `--parcial` ao comando de exportação e use outro nome de ZIP.
""")
    codigo("""
for semente in (67, 42, 69):
    for estrategia in ('aleatorio', 'diversidade'):
        caminho = RESULTADOS / f'principal/semente_{semente}/{estrategia}/concluida.json'
        r = json.loads(caminho.read_text())
        print(semente, estrategia, 'época escolhida:', r['epoca_escolhida'],
              'macro-F1 validação:', round(r['metricas_validacao_limiares_ajustados']['macro_f1'], 4))

from datetime import datetime, timezone
stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
ZIP_LEVE = RESULTADOS / f'resultados_colab_{stamp}.zip'
subprocess.run([sys.executable, '-m', 'scripts.exportar_resultados', '--resultados', str(RESULTADOS),
                '--saida', str(ZIP_LEVE)], cwd=RAIZ, check=True)
files.download(str(ZIP_LEVE))
""")
    markdown("""## 9. Opcional: baixar também os seis melhores modelos
O arquivo é grande, cerca de 2,6 GB. Para continuar a análise das curvas e métricas
locais, o ZIP leve basta. Para executar os modelos localmente, traga também este
arquivo. Os checkpoints de retomada `ultimo.pt` permanecem no Drive; não são
incluídos na exportação; ficam dentro de `_snapshots/`, com retenção limitada.
**Confira mais 2,6 GB livres antes de criar este ZIP opcional.**
Se a transferência pelo navegador falhar, baixe o arquivo
diretamente pela interface do Google Drive.

Não apague os checkpoints antes de concluirmos a avaliação no teste, que também
poderá ser executada no Colab.
""")
    codigo("""
ZIP_MODELOS = RESULTADOS / f'modelos_colab_{stamp}.zip'
subprocess.run([sys.executable, '-m', 'scripts.exportar_resultados', '--resultados', str(RESULTADOS),
                '--saida', str(ZIP_MODELOS), '--modelos'], cwd=RAIZ, check=True)
print('Arquivo no Drive:', ZIP_MODELOS)
# Descomente se quiser baixar pelo navegador:
# files.download(str(ZIP_MODELOS))
""")
    markdown("""## Referências e limites
- [BERTimbau — autores](https://huggingface.co/neuralmind/bert-base-portuguese-cased)
- [BERT no Transformers](https://huggingface.co/docs/transformers/model_doc/bert)
- [Reprodutibilidade no PyTorch](https://docs.pytorch.org/docs/stable/notes/randomness.html)
- [FAQ do Colab](https://research.google.com/colaboratory/faq.html)

GPUs e duração de sessões não são garantidas no Colab. Sementes e algoritmos
determinísticos controlam a execução no mesmo ambiente; não garantem resultados
idênticos entre diferentes hardwares e versões. As representações dos blocos são
agregadas sem atenção entre blocos. A avaliação por rótulos de IA e o possível
vazamento entre páginas quase duplicadas permanecem limitações do experimento.
""")
    notebook = {"cells": celulas, "metadata": {"colab": {"name": "treinar_colab.ipynb"},
                "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
                "language_info": {"name": "python"}, "accelerator": "GPU"},
                "nbformat": 4, "nbformat_minor": 4}
    destino = Path(destino)
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_text(json.dumps(notebook, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return notebook


if __name__ == "__main__":
    destino = RAIZ_PROJETO / "notebooks/treinar_colab.ipynb"
    criar_notebook(destino)
    print(destino)
