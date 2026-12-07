"""Sorteia candidatos e prepara fichas em branco para o piloto de anotação."""

import hashlib
import json
import random
from pathlib import Path

if __package__:
    from . import config
else:
    import config


ENTRADA = config.DIR_DADOS / "anotacoes" / "piloto" / "amostra.jsonl"
SAIDA = config.DIR_DADOS / "anotacoes" / "revisao_humana_pos"
SEMENTE = 42
N_EXEMPLOS = 5
VERSAO_MANUAL = "0.2"
CRITERIOS = (
    "termo_tecnico_sem_explicacao",
    "sigla_sem_apresentacao_previa",
    "inversao_ordem_direta",
)


def preparar_piloto(
    entrada: Path = ENTRADA,
    saida: Path = SAIDA,
    quantidade: int = N_EXEMPLOS,
    semente: int = SEMENTE,
) -> list[dict]:
    conteudo = entrada.read_bytes()
    candidatos = [json.loads(linha) for linha in conteudo.decode("utf-8").splitlines() if linha.strip()]
    if quantidade <= 0 or quantidade > len(candidatos):
        raise ValueError("Quantidade deve ser positiva e não exceder o total de candidatos.")
    if len({r["id"] for r in candidatos}) != len(candidatos):
        raise ValueError("Existem IDs repetidos entre os candidatos.")

    # A ordem do arquivo de entrada não interfere no sorteio.
    candidatos.sort(key=lambda r: r["id"])
    amostra = random.Random(semente).sample(candidatos, quantidade)
    fichas = [
        {
            "id_exemplo": r["id"],
            "id_documento": r["url"],
            "titulo": r["nome_servico"],
            "definicao": r["o_que_e"],
            "rotulos": dict.fromkeys(CRITERIOS),
            "evidencias": {criterio: [] for criterio in CRITERIOS},
            "duvidas": [],
            "status": "nao_iniciada",
            "anotador": None,
            "versao_manual": VERSAO_MANUAL,
            "tempo_segundos": None,
        }
        for r in amostra
    ]
    metadados = {
        "particao_origem": "candidatos",
        "conjunto_origem": "amostra do piloto",
        "arquivo_origem": entrada.name,
        "sha256_origem": hashlib.sha256(conteudo).hexdigest(),
        "semente": semente,
        "metodo": "random.Random(semente).sample, após ordenar por id",
        "quantidade": quantidade,
        "ids": [r["id"] for r in amostra],
        "versao_manual": VERSAO_MANUAL,
    }

    # Protege tanto o sorteio fixado quanto anotações preenchidas posteriormente.
    saida.mkdir(parents=True, exist_ok=False)
    for nome, registros in (("amostra", amostra), ("anotacoes", fichas)):
        with (saida / f"{nome}.jsonl").open("w", encoding="utf-8") as arquivo:
            for registro in registros:
                arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")
    (saida / "sorteio.json").write_text(
        json.dumps(metadados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return amostra


if __name__ == "__main__":
    amostra = preparar_piloto()
    print(f"Piloto: {len(amostra)} exemplos em {SAIDA}")
