"""Monta entradas supervisionadas, sem tokenizar nem acessar os rótulos do teste."""

import argparse
import hashlib
import json
from pathlib import Path

from scripts.config import RAIZ_PROJETO
from scripts.verificar_anotacoes_treinamento import CRITERIOS

SEMENTES = (67, 42, 69)
ESTRATEGIAS = ("aleatorio", "diversidade")


def ler(caminho):
    registros = [json.loads(linha) for linha in caminho.read_text(encoding="utf-8").splitlines()]
    return registros


def indexar(registros, campo):
    indice = {}
    for registro in registros:
        identificador = registro[campo]
        if type(identificador) is not int or identificador in indice:
            raise ValueError(f"ID inválido ou duplicado: {identificador}")
        indice[identificador] = registro
    return indice


def converter(ficha):
    if ficha["status"] != "concluida" or ficha["versao_manual"] != "0.2":
        raise ValueError(f"Ficha não liberada: {ficha['id_exemplo']}")
    if any(d["impede_conclusao"] and d["decisao"] is None for d in ficha["duvidas"]):
        raise ValueError(f"Dúvida impeditiva: {ficha['id_exemplo']}")
    rotulos = ficha["rotulos"]
    if set(rotulos) != set(CRITERIOS) or any(
        type(rotulos[c]) is not int or rotulos[c] not in (0, 1) for c in CRITERIOS
    ):
        raise ValueError(f"Rótulos inválidos: {ficha['id_exemplo']}")
    if any(not isinstance(ficha[k], str) or not ficha[k].strip() for k in ("titulo", "definicao")):
        raise ValueError(f"Texto ausente: {ficha['id_exemplo']}")
    return {
        "id_exemplo": ficha["id_exemplo"],
        "texto": ficha["titulo"] + "\n\n" + ficha["definicao"],
        "labels": [rotulos[c] for c in CRITERIOS],
    }


def preparar(raiz=RAIZ_PROJETO, saida=None):
    raiz = Path(raiz)
    saida = Path(saida) if saida is not None else raiz / "data/treinamento/preparado_v1"
    if saida.exists():
        raise FileExistsError(f"Saída já existe; escolha outra pasta: {saida}")
    fontes = {}

    def carregar(relativo):
        caminho = raiz / relativo
        fontes[relativo] = hashlib.sha256(caminho.read_bytes()).hexdigest()
        return ler(caminho)

    fichas = carregar("data/anotacoes/treinamento/anotacoes.jsonl")
    por_id = indexar(fichas, "id_exemplo")
    # Valida também fichas que eventualmente não apareçam em alguma seleção.
    for ficha in fichas:
        converter(ficha)
    validacao = carregar("data/anotacoes/validacao/anotacoes.jsonl")
    ids_validacao = set(indexar(validacao, "id_exemplo"))
    origem_validacao = carregar("data/particoes/validacao.jsonl")
    if len(validacao) != 200 or len(origem_validacao) != 200:
        raise ValueError("Validação deve conter os 200 serviços fixados")
    for ficha, origem in zip(validacao, origem_validacao):
        if (ficha["id_exemplo"], ficha["titulo"], ficha["definicao"]) != (
            origem["id"], origem["nome_servico"], origem["o_que_e"]
        ):
            raise ValueError("Validação difere da partição de origem")
    # Somente IDs da partição de teste são lidos; suas anotações não são acessadas.
    ids_teste = set(indexar(carregar("data/particoes/teste.jsonl"), "id"))
    if set(por_id) & (ids_validacao | ids_teste) or ids_validacao & ids_teste:
        raise ValueError("Sobreposição de IDs entre treinamento, validação e teste")
    arquivos = {"validacao.jsonl": [converter(f) for f in validacao]}
    uniao = set()
    execucoes = []
    for semente in SEMENTES:
        for estrategia in ESTRATEGIAS:
            selecao = carregar(f"data/selecoes/semente_{semente}/{estrategia}.jsonl")
            ids = set(indexar(selecao, "id"))
            if len(selecao) != 50:
                raise ValueError("Cada seleção deve conter 50 exemplos únicos")
            registros = []
            for origem in selecao:
                ficha = por_id.get(origem["id"])
                if ficha is None:
                    raise ValueError(f"Anotação ausente: {origem['id']}")
                if (ficha["titulo"], ficha["definicao"]) != (origem["nome_servico"], origem["o_que_e"]):
                    raise ValueError(f"Texto da seleção difere da anotação: {origem['id']}")
                registros.append(converter(ficha))
            uniao.update(ids)
            nome = f"semente_{semente}/{estrategia}.jsonl"
            arquivos[nome] = registros
            execucoes.append({"semente_selecao": semente, "estrategia": estrategia,
                              "arquivo_treino": nome, "arquivo_validacao": "validacao.jsonl"})
    if uniao != set(por_id) or len(uniao) != 241:
        raise ValueError("As seleções e as 241 anotações não representam a mesma união")
    manifesto = {
        "versao": 1, "criterios_na_ordem_das_labels": list(CRITERIOS),
        "formato_texto": "titulo + dois saltos de linha + definicao integral",
        "autoria_rotulos": sorted({f["anotador"] for f in fichas + validacao}),
        "fontes_sha256": fontes, "execucoes": execucoes,
        "modelo_e_configuracao": "a definir no próximo incremento",
        "sementes_treinamento": "a definir; usar a mesma semente em cada par",
        "arquivos": {},
    }
    # Só grava depois de validar todas as entradas, sem sobrescrever saídas.
    saida.mkdir(parents=True, exist_ok=False)
    for nome, registros in arquivos.items():
        destino = saida / nome
        destino.parent.mkdir(parents=True, exist_ok=True)
        conteudo = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros)
        destino.write_text(conteudo, encoding="utf-8")
        manifesto["arquivos"][nome] = {
            "quantidade": len(registros),
            "sha256": hashlib.sha256(conteudo.encode("utf-8")).hexdigest(),
        }
    (saida / "manifesto.json").write_text(
        json.dumps(manifesto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return manifesto


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--saida", type=Path)
    args = parser.parse_args()
    resultado = preparar(saida=args.saida)
    print(json.dumps(resultado["arquivos"], ensure_ascii=False, indent=2))
