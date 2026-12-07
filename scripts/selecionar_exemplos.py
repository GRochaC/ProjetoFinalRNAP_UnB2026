"""Seleciona candidatos aleatoriamente e por representantes de clusters KMeans."""

import argparse
import hashlib
import json
import random
import time
from importlib.metadata import version
from pathlib import Path

import numpy as np
from sklearn.cluster import KMeans
from threadpoolctl import threadpool_limits

if __package__:
    from . import config
    from .gerar_embeddings import ENTRADA, ORCAMENTO, SEMENTES, SAIDA as DIR_EMBEDDINGS, carregar_candidatos
else:
    import config
    from gerar_embeddings import ENTRADA, ORCAMENTO, SEMENTES, SAIDA as DIR_EMBEDDINGS, carregar_candidatos


SAIDA = config.DIR_DADOS / "selecoes"


def selecionar_diversidade(vetores, quantidade, semente):
    if not 0 < quantidade <= len(vetores):
        raise ValueError("Orçamento inválido.")
    agrupador = KMeans(n_clusters=quantidade, random_state=semente, n_init=10, algorithm="lloyd")
    # Uma thread reduz variações numéricas e evita excesso de paralelismo neste corpus pequeno.
    with threadpool_limits(limits=1):
        grupos = agrupador.fit_predict(vetores)
    escolhidos, distancias = [], []
    for grupo in range(quantidade):
        membros = np.flatnonzero(grupos == grupo)
        if not len(membros):
            raise ValueError("Cluster vazio: não foi possível obter um representante por grupo.")
        quadrados = np.sum((vetores[membros] - agrupador.cluster_centers_[grupo]) ** 2, axis=1)
        # Os vetores seguem IDs crescentes; argmin desempata pelo menor ID.
        posicao = int(np.argmin(quadrados))
        escolhidos.append(int(membros[posicao]))
        distancias.append(float(quadrados[posicao]))
    return escolhidos, grupos, distancias


def salvar_jsonl(caminho, registros):
    caminho.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros), encoding="utf-8")


def executar(entrada=ENTRADA, embeddings=DIR_EMBEDDINGS, saida=SAIDA,
             sementes=SEMENTES, quantidade=ORCAMENTO):
    inicio = time.perf_counter()
    if saida.exists():
        raise FileExistsError(f"A saída já existe: {saida}.")
    registros, hash_origem = carregar_candidatos(entrada)
    ids = [r["id"] for r in registros]
    metadados_embeddings = json.loads((embeddings / "metadados.json").read_text(encoding="utf-8"))
    ids_embeddings = json.loads((embeddings / "ids.json").read_text(encoding="utf-8"))
    arquivo_vetores = embeddings / "embeddings.npy"
    hash_vetores = hashlib.sha256(arquivo_vetores.read_bytes()).hexdigest()
    if (not metadados_embeddings["embeddings_gerados"]
            or metadados_embeddings["sha256_entrada"] != hash_origem
            or ids_embeddings != ids
            or metadados_embeddings["sha256_embeddings"] != hash_vetores):
        raise ValueError("Os embeddings não correspondem ao corpus e aos metadados.")
    vetores = np.load(arquivo_vetores, allow_pickle=False)
    if (vetores.shape != (len(registros), metadados_embeddings["dimensoes"])
            or not np.isfinite(vetores).all()
            or not np.allclose(np.linalg.norm(vetores, axis=1), 1.0, atol=1e-5)):
        raise ValueError("Matriz de embeddings inválida ou não normalizada.")
    if not 0 < quantidade <= len(registros) or len(set(sementes)) != len(sementes) or not sementes:
        raise ValueError("Orçamento ou sementes inválidos.")

    repeticoes = []
    uniao = set()
    resultados = []
    for semente in sementes:
        inicio_repeticao = time.perf_counter()
        aleatorios = random.Random(semente).sample(range(len(registros)), quantidade)
        tempo_aleatorio = time.perf_counter() - inicio_repeticao
        inicio_diversidade = time.perf_counter()
        diversos, grupos, distancias = selecionar_diversidade(vetores, quantidade, semente)
        tempo_diversidade = time.perf_counter() - inicio_diversidade
        if len(set(diversos)) != quantidade or len(set(aleatorios)) != quantidade:
            raise ValueError("A seleção deve conter B exemplos distintos por estratégia.")
        ids_aleatorios = [ids[i] for i in aleatorios]
        ids_diversos = [ids[i] for i in diversos]
        uniao.update(ids_aleatorios + ids_diversos)
        repeticoes.append({
            "semente": semente,
            "ids_aleatorio": ids_aleatorios,
            "ids_diversidade": ids_diversos,
            "sobreposicao": sorted(set(ids_aleatorios) & set(ids_diversos)),
            "duracao_aleatorio_segundos": tempo_aleatorio,
            "duracao_diversidade_segundos": tempo_diversidade,
            "representantes": [
                {"cluster": grupo, "id": ids[indice], "distancia_quadrada_centro": distancia,
                 "tamanho_cluster": int(np.count_nonzero(grupos == grupo))}
                for grupo, (indice, distancia) in enumerate(zip(diversos, distancias))
            ],
        })
        resultados.append((semente, aleatorios, diversos, grupos))
        print(f"Semente {semente}: {quantidade} aleatórios e {quantidade} diversos; "
              f"{len(repeticoes[-1]['sobreposicao'])} em comum.", flush=True)

    # Calcula tudo antes de gravar; recusa sobrescrever seleções anteriores.
    saida.mkdir(parents=True, exist_ok=False)
    for semente, aleatorios, diversos, grupos in resultados:
        pasta = saida / f"semente_{semente}"
        pasta.mkdir()
        salvar_jsonl(pasta / "aleatorio.jsonl", [registros[i] for i in aleatorios])
        salvar_jsonl(pasta / "diversidade.jsonl", [registros[i] for i in diversos])
        salvar_jsonl(pasta / "clusters.jsonl", [
            {"id": identificador, "cluster": int(grupo)} for identificador, grupo in zip(ids, grupos)
        ])
    # A ordem para anotação independe da estratégia; não contém sua procedência nem rótulos.
    ids_anotacao = sorted(uniao)
    random.Random(42).shuffle(ids_anotacao)
    por_id = {r["id"]: r for r in registros}
    salvar_jsonl(saida / "uniao_para_anotar.jsonl", [
        {"id": identificador, "titulo": por_id[identificador]["nome_servico"],
         "definicao": por_id[identificador]["o_que_e"]} for identificador in ids_anotacao
    ])
    metadados = {
        "sementes": list(sementes), "orcamento": quantidade,
        "quantidade_candidatos": len(registros), "sha256_candidatos": hash_origem,
        "sha256_embeddings": hash_vetores,
        "metadados_embeddings": metadados_embeddings,
        "metodo_aleatorio": "random.Random(semente).sample sem reposição, com IDs crescentes",
        "metodo_diversidade": "KMeans sobre vetores L2; representante mais próximo do centro dentro de cada cluster",
        "parametros_kmeans": {"n_clusters": quantidade, "n_init": 10, "algorithm": "lloyd",
                              "max_iter": 300, "tol": 0.0001, "init": "k-means++", "threads": 1},
        "desempate": "menor ID entre distâncias mínimas iguais",
        "repeticoes": repeticoes, "quantidade_uniao": len(uniao),
        "semente_ordem_anotacao": 42,
        "duracao_segundos": time.perf_counter() - inicio,
        "versoes": {p: version(p) for p in ("numpy", "scikit-learn", "threadpoolctl")},
    }
    (saida / "metadados.json").write_text(json.dumps(metadados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"União: {len(uniao)} exemplos únicos em {saida}", flush=True)
    return metadados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=ENTRADA)
    parser.add_argument("--embeddings", type=Path, default=DIR_EMBEDDINGS)
    parser.add_argument("--saida", type=Path, default=SAIDA)
    args = parser.parse_args()
    executar(args.entrada, args.embeddings, args.saida)
