"""Entrada para novas execuções: treino local e snapshots verificados no Drive."""

import argparse
import shutil
from pathlib import Path

from scripts.config import RAIZ_PROJETO
from scripts.persistir_checkpoints import Persistencia


def executar_seguro(raiz, resultados, local, semente, estrategia, modo="ensaio",
                    dispositivo="cuda", fabrica=None, minimo_local_bytes=8_000_000_000):
    from scripts import treinar_avaliador as treino

    raiz, resultados, local = Path(raiz), Path(resultados), Path(local)
    relativo = Path(modo) / f"semente_{semente}" / estrategia
    local.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(local).free < minimo_local_bytes:
        raise OSError("Reserve pelo menos 8 GB livres no disco local do Colab para checkpoints e cópias temporárias")
    persistencia = Persistencia(local / relativo, resultados / relativo)
    persistencia.restaurar()
    gravar_original = treino.gravar_json

    def gravar_monitorado(caminho, valor):
        gravar_original(caminho, valor)
        if Path(caminho).name == "ambiente.json":
            persistencia.iniciar()
        elif Path(caminho).name == "historico.json":
            persistencia.salvar_epoca(valor[-1]["epoca"])

    # Adapta apenas o processo atual. O arquivo do loop usado no experimento v1
    # permanece idêntico ao registrado nos contratos e na avaliação em andamento.
    treino.gravar_json = gravar_monitorado
    try:
        kwargs = {"fabrica": fabrica} if fabrica is not None else {}
        resultado = treino.executar(raiz, local, semente, estrategia, modo,
                                   retomar=True, dispositivo=dispositivo, **kwargs)
    finally:
        treino.gravar_json = gravar_original
    persistencia.publicar()
    return resultado


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=RAIZ_PROJETO)
    parser.add_argument("--resultados", type=Path, required=True)
    parser.add_argument("--local", type=Path, default=Path("/content/rnap_trabalho_v2"))
    parser.add_argument("--semente", type=int, choices=(67, 42, 69), required=True)
    parser.add_argument("--estrategia", choices=("aleatorio", "diversidade"), required=True)
    parser.add_argument("--modo", choices=("ensaio", "principal"), default="ensaio")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    executar_seguro(args.raiz, args.resultados, args.local, args.semente, args.estrategia,
                    args.modo, "cpu" if args.cpu else "cuda")
