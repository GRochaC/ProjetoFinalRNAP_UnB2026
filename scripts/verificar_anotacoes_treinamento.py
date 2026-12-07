"""Verifica as fichas de treinamento sem acessar estratégias ou rótulos históricos.

Execute da raiz: python3 -m scripts.verificar_anotacoes_treinamento
As verificações estruturais não substituem a revisão linguística das decisões.
"""

import hashlib
import json
from collections import Counter
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
ENTRADA = RAIZ / "data/selecoes/uniao_para_anotar.jsonl"
FICHAS = RAIZ / "data/anotacoes/treinamento/anotacoes.jsonl"
CRITERIOS = (
    "termo_tecnico_sem_explicacao",
    "sigla_sem_apresentacao_previa",
    "inversao_ordem_direta",
)
HASH_ENTRADA = "f5990b244d118054a9b73b5100a59233f5e8b9ea97bedab8f54e469f5336e25a"


def ler_jsonl(caminho):
    linhas = caminho.read_text(encoding="utf-8").splitlines()
    assert all(linhas), f"Linha vazia em {caminho}"
    return [json.loads(linha) for linha in linhas]


def verificar():
    origem, fichas = ler_jsonl(ENTRADA), ler_jsonl(FICHAS)
    digest = hashlib.sha256(ENTRADA.read_bytes()).hexdigest()
    assert digest == HASH_ENTRADA, "A entrada foi alterada desde a anotação"
    assert len(origem) == len(fichas) == 241
    for registros, campo in ((origem, "id"), (fichas, "id_exemplo")):
        ids = [(type(x[campo]).__name__, x[campo]) for x in registros]
        assert len(set(ids)) == 241, "IDs duplicados"
    for posicao, (src, ficha) in enumerate(zip(origem, fichas), 1):
        contexto = f"posição {posicao}, ID {src['id']}"
        assert type(src["id"]) is type(ficha["id_exemplo"]), contexto
        assert src["id"] == ficha["id_exemplo"], contexto
        assert all(src[k] == ficha[k] for k in ("titulo", "definicao")), contexto
        assert ficha["versao_manual"] == "0.2", contexto
        assert ficha["anotador"] == "agente_ia", contexto
        assert ficha["tempo_segundos"] is None, contexto
        assert set(ficha["rotulos"]) == set(CRITERIOS), contexto
        assert set(ficha["evidencias"]) == set(CRITERIOS), contexto
        assert isinstance(ficha["duvidas"], list), contexto
        bloqueios = []
        for duvida in ficha["duvidas"]:
            assert set(duvida) == {
                "criterio", "trecho", "questao", "impede_conclusao",
                "decisao", "responsavel_decisao", "fonte",
            }, contexto
            assert duvida["criterio"] in (*CRITERIOS, "extracao"), contexto
            assert type(duvida["impede_conclusao"]) is bool, contexto
            assert isinstance(duvida["questao"], str) and duvida["questao"].strip(), contexto
            assert isinstance(duvida["trecho"], str) and duvida["trecho"], contexto
            assert any(duvida["trecho"] in ficha[k] for k in ("titulo", "definicao")), contexto
            if duvida["decisao"] is not None:
                assert isinstance(duvida["decisao"], str) and duvida["decisao"].strip(), contexto
                assert duvida["responsavel_decisao"], contexto
            if duvida["impede_conclusao"] and duvida["decisao"] is None:
                bloqueios.append(duvida["criterio"])
        for criterio in CRITERIOS:
            rotulo, evidencias = ficha["rotulos"][criterio], ficha["evidencias"][criterio]
            assert rotulo is None or (type(rotulo) is int and rotulo in (0, 1)), contexto
            assert isinstance(evidencias, list), contexto
            if rotulo == 1:
                assert evidencias, f"Positivo sem evidência: {contexto}, {criterio}"
            else:
                assert not evidencias, contexto
            if rotulo is None:
                assert criterio in bloqueios or "extracao" in bloqueios, contexto
            if criterio in bloqueios:
                assert rotulo is None, contexto
            for evidencia in evidencias:
                assert isinstance(evidencia["trecho"], str) and evidencia["trecho"], contexto
                assert any(evidencia["trecho"] in ficha[k] for k in ("titulo", "definicao")), (
                    f"Evidência não literal: {contexto}, {criterio}"
                )
                assert isinstance(evidencia["justificativa"], str) and evidencia["justificativa"].strip(), contexto
                if criterio == "inversao_ordem_direta":
                    assert isinstance(evidencia["ordem_direta"], str) and evidencia["ordem_direta"].strip(), contexto
        pendente = bool(bloqueios) or any(v is None for v in ficha["rotulos"].values())
        assert ficha["status"] == ("pendente_revisao" if pendente else "concluida"), contexto
    return {
        "entrada_sha256": digest,
        "fichas_sha256": hashlib.sha256(FICHAS.read_bytes()).hexdigest(),
        "quantidade_examinada": len(fichas),
        "status": dict(Counter(x["status"] for x in fichas)),
        "rotulos": {
            k: {"positivos": sum(x["rotulos"][k] == 1 for x in fichas),
                "negativos": sum(x["rotulos"][k] == 0 for x in fichas),
                "nulos": sum(x["rotulos"][k] is None for x in fichas)}
            for k in CRITERIOS
        },
        "ids_pendentes": [x["id_exemplo"] for x in fichas if x["status"] == "pendente_revisao"],
        "duvidas": {
            "total": sum(len(x["duvidas"]) for x in fichas),
            "resolvidas": sum(d["decisao"] is not None for x in fichas for d in x["duvidas"]),
            "abertas_impeditivas": sum(d["decisao"] is None and d["impede_conclusao"] for x in fichas for d in x["duvidas"]),
            "abertas_nao_impeditivas": sum(d["decisao"] is None and not d["impede_conclusao"] for x in fichas for d in x["duvidas"]),
        },
    }


if __name__ == "__main__":
    print(json.dumps(verificar(), ensure_ascii=False, indent=2))
