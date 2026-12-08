"""Exporta resultados leves ou melhores modelos, sem otimizadores nem caches."""

import argparse
import hashlib
import json
import zipfile
from pathlib import Path


LEVE = ("execucao.json", "ambiente.json", "pip_freeze.txt", "historico.json",
        "limiares.json", "previsoes_validacao.jsonl", "concluida.json")


def exportar(resultados, saida, modelos=False, parcial=False):
    resultados, saida = Path(resultados), Path(saida)
    conteudos, concluidas, faltantes = {}, [], []
    for semente in (67, 42, 69):
        for estrategia in ("aleatorio", "diversidade"):
            nome = f"principal/semente_{semente}/{estrategia}"
            pasta = resultados / nome
            if not (pasta / "concluida.json").exists():
                faltantes.append(nome)
                continue
            resumo = json.loads((pasta / "concluida.json").read_text(encoding="utf-8"))
            if resumo["modo"] != "principal" or resumo["semente_selecao"] != semente or resumo["estrategia"] != estrategia:
                raise ValueError(f"Identificação inconsistente: {nome}")
            if resumo["treino_servicos"] != 50 or resumo["validacao_servicos"] != 200:
                raise ValueError(f"Execução principal incompleta: {nome}")
            checkpoint = pasta / "melhor.pt"
            if not checkpoint.exists() or hashlib.sha256(checkpoint.read_bytes()).hexdigest() != resumo["checkpoint_sha256"]:
                raise ValueError(f"Checkpoint ausente ou alterado: {nome}")
            opcionais = ("salvamento.json",) if (pasta / "salvamento.json").is_file() else ()
            if opcionais:
                marcador = pasta / "publicacao.json"
                if not marcador.is_file():
                    raise ValueError(f"Publicação v2 ainda não confirmada: {nome}")
                publicacao = json.loads(marcador.read_text(encoding="utf-8"))
                exigidos = set(LEVE) | {"melhor.pt", "salvamento.json"}
                if publicacao["versao_salvamento"] != 2 or set(publicacao["arquivos_sha256"]) != exigidos:
                    raise ValueError(f"Manifesto de publicação v2 inválido: {nome}")
                for arquivo, digest in publicacao["arquivos_sha256"].items():
                    with (pasta / arquivo).open("rb") as fonte:
                        if hashlib.file_digest(fonte, "sha256").hexdigest() != digest:
                            raise ValueError(f"Arquivo publicado divergente: {nome}/{arquivo}")
            for arquivo in LEVE + opcionais + (("melhor.pt",) if modelos else ()):
                caminho = pasta / arquivo
                if not caminho.is_file():
                    raise FileNotFoundError(caminho)
                conteudos[f"{nome}/{arquivo}"] = caminho
            concluidas.append(nome)
    if faltantes and not parcial:
        raise ValueError(f"Ainda faltam {len(faltantes)} execuções; use --parcial para exportar progresso")
    if not concluidas:
        raise ValueError("Nenhuma execução principal concluída para exportar")
    manifesto = {"tipo": "modelos_e_resultados" if modelos else "resultados_leves",
                 "concluidas": concluidas, "faltantes": faltantes,
                 "arquivos_sha256": {nome: hashlib.sha256(p.read_bytes()).hexdigest() for nome, p in conteudos.items()},
                 "teste_avaliado": False}
    saida.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(saida, "x", compression=zipfile.ZIP_DEFLATED) as pacote:
        for nome, caminho in conteudos.items():
            pacote.write(caminho, nome)
        pacote.writestr("exportacao_manifesto.json", json.dumps(manifesto, ensure_ascii=False, indent=2))
    return manifesto


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--resultados", type=Path, required=True)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--modelos", action="store_true")
    parser.add_argument("--parcial", action="store_true")
    args = parser.parse_args()
    resultado = exportar(args.resultados, args.saida, args.modelos, args.parcial)
    print(json.dumps({"concluidas": len(resultado["concluidas"]), "faltantes": len(resultado["faltantes"]), "saida": str(args.saida)}))
