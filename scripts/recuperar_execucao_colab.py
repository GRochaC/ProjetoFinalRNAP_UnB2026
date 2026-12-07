"""Retoma uma execução no disco local e copia seus resultados concluídos ao Drive.

Não modifica os scripts assinados pelo contrato de treinamento nem os checkpoints
do Drive durante o treino. Se a sessão for encerrada antes da cópia final, os
checkpoints originais do Drive continuam disponíveis.
"""

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path


ARQUIVOS_FINAIS = ("melhor.pt", "execucao.json", "ambiente.json", "pip_freeze.txt",
                   "historico.json", "limiares.json", "previsoes_validacao.jsonl")


def digest(caminho):
    with Path(caminho).open("rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest()


def copiar_conferindo(origem, destino):
    shutil.copyfile(origem, destino)
    if digest(origem) != digest(destino):
        raise OSError(f"Cópia incompleta ou divergente: {destino}")


def recuperar(raiz, resultados, local, semente=69, estrategia="diversidade"):
    raiz, resultados, local = Path(raiz), Path(resultados), Path(local)
    relativo = Path("principal") / f"semente_{semente}" / estrategia
    origem, trabalho = resultados / relativo, local / relativo
    if not (origem / "execucao.json").is_file():
        raise FileNotFoundError("Contrato original da execução não encontrado no Drive")
    if origem.resolve() == trabalho.resolve():
        raise ValueError("A pasta de recuperação deve ser diferente da pasta do Drive")
    contrato = json.loads((origem / "execucao.json").read_text())
    if (contrato["modo"], contrato["semente_selecao"], contrato["estrategia"]) != ("principal", semente, estrategia):
        raise ValueError("Identificação da execução incompatível")
    if not trabalho.exists():
        if not (origem / "ultimo.pt").is_file():
            raise FileNotFoundError("Checkpoint ultimo.pt não encontrado; não será iniciado treino do zero")
        arquivos = [origem / nome for nome in (*ARQUIVOS_FINAIS, "ultimo.pt") if (origem / nome).is_file()]
        # Espaço para os arquivos copiados, um checkpoint temporário e margem.
        necessario = sum(a.stat().st_size for a in arquivos) + (origem / "ultimo.pt").stat().st_size + 500_000_000
        local.mkdir(parents=True, exist_ok=True)
        if shutil.disk_usage(local).free < necessario:
            raise OSError("Espaço local insuficiente para copiar e salvar os checkpoints")
        trabalho.mkdir(parents=True)
        for arquivo in arquivos:
            print(f"Copiando para o disco local: {arquivo.name}", flush=True)
            copiar_conferindo(arquivo, trabalho / arquivo.name)
        (trabalho / "copia_inicial_conferida.json").write_text("{}\n")
    else:
        if not (trabalho / "copia_inicial_conferida.json").is_file():
            raise OSError("Cópia local inicial incompleta; preserve a pasta e use outro --local")
        if json.loads((trabalho / "execucao.json").read_text()) != contrato:
            raise ValueError("A recuperação local pertence a outra configuração")
    comando = [sys.executable, "-m", "scripts.treinar_avaliador", "--raiz", str(raiz),
               "--saida", str(local), "--semente", str(semente), "--estrategia", estrategia,
               "--modo", "principal", "--retomar"]
    print("Retomando apenas esta execução no disco local do Colab.", flush=True)
    subprocess.run(comando, cwd=raiz, check=True)
    resumo = json.loads((trabalho / "concluida.json").read_text())
    if digest(trabalho / "melhor.pt") != resumo["checkpoint_sha256"]:
        raise OSError("Checkpoint final local difere do resumo")
    # Sem rename no Drive. Copia e verifica cada arquivo; publica a conclusão
    # somente depois do modelo, métricas e metadados estarem íntegros no destino.
    for nome in ARQUIVOS_FINAIS:
        print(f"Copiando resultado concluído para o Drive: {nome}", flush=True)
        copiar_conferindo(trabalho / nome, origem / nome)
    copiar_conferindo(trabalho / "concluida.json", origem / "concluida.json")
    # O ultimo.pt original é preservado. Ele deixa de ser necessário quando
    # concluida.json existe; o exportador usa somente o melhor.pt final.
    print("Recuperação concluída e conferida no Drive. Pode executar a parte 8.", flush=True)
    return resumo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=Path("/content/rnap_projeto"))
    parser.add_argument("--resultados", type=Path, default=Path("/content/drive/MyDrive/RNAP_trabalho2/bertimbau_v1"))
    parser.add_argument("--local", type=Path, default=Path("/content/rnap_recuperacao"))
    parser.add_argument("--semente", type=int, choices=(67, 42, 69), default=69)
    parser.add_argument("--estrategia", choices=("aleatorio", "diversidade"), default="diversidade")
    args = parser.parse_args()
    recuperar(args.raiz, args.resultados, args.local, args.semente, args.estrategia)
