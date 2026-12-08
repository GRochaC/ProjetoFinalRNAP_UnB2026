"""Gera um ZIP portátil somente com código, configurações e treino/validação."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path

from scripts.config import RAIZ_PROJETO


def empacotar(saida, raiz=RAIZ_PROJETO):
    raiz, saida = Path(raiz), Path(saida)
    arquivos = [
        "scripts/__init__.py", "scripts/config.py", "scripts/preparar_treinamento.py",
        "scripts/verificar_anotacoes_treinamento.py", "scripts/auditar_tokenizacao.py",
        "scripts/treinar_avaliador.py", "scripts/exportar_resultados.py",
        "scripts/persistir_checkpoints.py", "scripts/treinar_colab_seguro.py",
        "configs/bertimbau_base_v1.json", "configs/treinamento_colab_v1.json",
        "requirements-colab.txt",
    ]
    dados = "data/treinamento/preparado_v1/"
    manifesto = json.loads((raiz / dados / "manifesto.json").read_text(encoding="utf-8"))
    permitidos = {"validacao.jsonl", *[f"semente_{s}/{e}.jsonl" for s in (67, 42, 69)
                                      for e in ("aleatorio", "diversidade")]}
    if set(manifesto["arquivos"]) != permitidos:
        raise ValueError("Manifesto deve conter exatamente seis treinos e validação")
    arquivos.append(dados + "manifesto.json")
    for nome, info in manifesto["arquivos"].items():
        caminho = raiz / dados / nome
        if hashlib.sha256(caminho.read_bytes()).hexdigest() != info["sha256"]:
            raise ValueError(f"Hash divergente: {nome}")
        arquivos.append(dados + nome)
    conteudos = {nome: (raiz / nome).read_bytes() for nome in arquivos}
    hashes = {nome: hashlib.sha256(conteudo).hexdigest() for nome, conteudo in conteudos.items()}
    saida.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(saida, "x", compression=zipfile.ZIP_DEFLATED) as pacote:
        for nome, conteudo in conteudos.items():
            pacote.writestr(nome, conteudo)
        pacote.writestr("pacote_manifesto.json", json.dumps({"arquivos_sha256": hashes,
                        "inclui_teste": False, "inclui_pesos": False}, indent=2))
    return {"arquivo": str(saida), "bytes": saida.stat().st_size,
            "sha256": hashlib.sha256(saida.read_bytes()).hexdigest(), "quantidade_arquivos": len(conteudos) + 1}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path, default=RAIZ_PROJETO / "dist/rnap_colab_v2.zip")
    args = parser.parse_args()
    print(json.dumps(empacotar(args.saida), indent=2))
