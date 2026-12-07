"""Congela os 200 serviços de teste no formato do treinamento, sem inferência."""

import argparse
import hashlib
import json
from pathlib import Path

from scripts.config import RAIZ_PROJETO
from scripts.preparar_treinamento import converter, indexar, ler
from scripts.verificar_anotacoes_avaliacao import HASHES
from scripts.verificar_anotacoes_treinamento import CRITERIOS


def digest(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def preparar(raiz=RAIZ_PROJETO, saida=None):
    raiz = Path(raiz)
    saida = Path(saida) if saida else raiz / "data/avaliacao/preparado_v1"
    if saida.exists():
        raise FileExistsError(f"Saída já existe: {saida}")
    fontes = {}

    def carregar(nome):
        caminho = raiz / nome
        fontes[nome] = digest(caminho)
        return ler(caminho)

    origem_nome = "data/particoes/teste.jsonl"
    origem = carregar(origem_nome)
    if fontes[origem_nome] != HASHES["teste"]:
        raise ValueError("Partição de teste alterada")
    fichas = carregar("data/anotacoes/teste/anotacoes.jsonl")
    por_id = indexar(fichas, "id_exemplo")
    ids = set(indexar(origem, "id"))
    if len(origem) != 200 or set(por_id) != ids:
        raise ValueError("Teste deve conter exatamente os 200 IDs fixados")
    registros = []
    for r in origem:
        f = por_id[r["id"]]
        if (f["titulo"], f["definicao"]) != (r["nome_servico"], r["o_que_e"]):
            raise ValueError(f"Texto do teste alterado: {r['id']}")
        registros.append(converter(f))
    for nome in ("candidatos", "validacao"):
        outros = carregar(f"data/particoes/{nome}.jsonl")
        if ids & set(indexar(outros, "id")):
            raise ValueError(f"Sobreposição de IDs: teste e {nome}")
        if {r["url"] for r in origem} & {r["url"] for r in outros}:
            raise ValueError(f"Sobreposição de URLs: teste e {nome}")
        textos = lambda rs: {(" ".join(r["nome_servico"].split()),
                              " ".join(r["o_que_e"].split())) for r in rs}
        if textos(origem) & textos(outros):
            raise ValueError(f"Texto exato repetido: teste e {nome}")
    treino = carregar("data/anotacoes/treinamento/anotacoes.jsonl")
    validacao = carregar("data/anotacoes/validacao/anotacoes.jsonl")
    for outros in (treino, validacao):
        if ids & set(indexar(outros, "id_exemplo")):
            raise ValueError("Sobreposição com anotações de treino/validação")
    preparado = raiz / "data/treinamento/preparado_v1"
    manifesto_treino = json.loads((preparado / "manifesto.json").read_text())
    fontes["data/treinamento/preparado_v1/manifesto.json"] = digest(preparado / "manifesto.json")
    for nome, info in manifesto_treino["arquivos"].items():
        if digest(preparado / nome) != info["sha256"]:
            raise ValueError(f"Treino/validação preparado alterado: {nome}")
        if ids & set(indexar(ler(preparado / nome), "id_exemplo")):
            raise ValueError(f"Sobreposição com entrada preparada: {nome}")
    conteudo = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros)
    manifesto = {
        "versao": 1, "quantidade": 200,
        "criterios_na_ordem_das_labels": list(CRITERIOS),
        "formato_texto": "titulo + dois saltos de linha + definicao integral",
        "fontes_sha256": fontes,
        "manifesto_treinamento_sha256": digest(preparado / "manifesto.json"),
        "arquivos": {"teste.jsonl": {"quantidade": 200,
                     "sha256": hashlib.sha256(conteudo.encode()).hexdigest()}},
        "autoria_rotulos": sorted({f["anotador"] for f in fichas}),
        "teste_avaliado": False,
        "limitacao": "Rótulos de IA com adjudicações humanas; possível similaridade entre páginas de partições distintas.",
    }
    saida.mkdir(parents=True, exist_ok=False)
    (saida / "teste.jsonl").write_text(conteudo, encoding="utf-8")
    (saida / "manifesto.json").write_text(json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifesto


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    print(json.dumps(preparar(saida=args.saida), ensure_ascii=False, indent=2))
