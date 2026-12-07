"""Audita os comprimentos e, opcionalmente, gera embeddings dos candidatos."""

import argparse
import hashlib
import json
import platform
import time
from importlib.metadata import version
from pathlib import Path

if __package__:
    from . import config
else:
    import config


MODELO = "intfloat/multilingual-e5-small"
REVISAO = "614241f622f53c4eeff9890bdc4f31cfecc418b3"
SEMENTES = (67, 42, 69)
ORCAMENTO = 50
LIMITE_TOKENS = 512
PREFIXO = "query: "
ENTRADA = config.DIR_DADOS / "particoes" / "candidatos.jsonl"
SAIDA = config.DIR_DADOS / "embeddings" / "blocos_v1"
CACHE = config.RAIZ_PROJETO / ".cache" / "huggingface"


def preparar_blocos(tokenizer, registros: list[dict]) -> tuple[list[dict], list[int], list[int], list[dict]]:
    """Fatia IDs de tokens sem decodificar, perder ou repetir conteúdo."""
    prefixo = tokenizer(PREFIXO, add_special_tokens=False)["input_ids"]
    # Esta revisão usa XLM-R: <s> + entrada + </s>.
    if tokenizer("", add_special_tokens=True)["input_ids"] != [tokenizer.bos_token_id, tokenizer.eos_token_id]:
        raise ValueError("Formato de tokens especiais diferente do esperado para o modelo fixado.")
    capacidade = LIMITE_TOKENS - len(prefixo) - tokenizer.num_special_tokens_to_add(pair=False)
    if capacidade <= 0:
        raise ValueError("O prefixo não deixa espaço para conteúdo.")
    blocos, donos, pesos, comprimentos = [], [], [], []
    for indice, registro in enumerate(registros):
        conteudo = tokenizer(
            registro["nome_servico"] + "\n\n" + registro["o_que_e"],
            add_special_tokens=False, truncation=False,
        )["input_ids"]
        if not conteudo:
            raise ValueError(f"Conteúdo sem tokens no ID {registro['id']}.")
        tamanhos_blocos = []
        for inicio in range(0, len(conteudo), capacidade):
            parte = conteudo[inicio:inicio + capacidade]
            ids_bloco = [tokenizer.bos_token_id] + prefixo + parte + [tokenizer.eos_token_id]
            bloco = {"input_ids": ids_bloco, "attention_mask": [1] * len(ids_bloco)}
            if len(bloco["input_ids"]) > LIMITE_TOKENS:
                raise ValueError("Bloco excede o limite de tokens.")
            blocos.append(bloco)
            donos.append(indice)
            pesos.append(len(parte))
            tamanhos_blocos.append(len(bloco["input_ids"]))
        comprimentos.append({
            "id": registro["id"], "tokens_conteudo": len(conteudo),
            "tokens": len(conteudo) + len(prefixo) + tokenizer.num_special_tokens_to_add(pair=False),
            "quantidade_blocos": len(tamanhos_blocos), "tokens_por_bloco": tamanhos_blocos,
        })
    return blocos, donos, pesos, comprimentos


def combinar_blocos(vetores, donos, pesos, quantidade):
    import numpy as np

    combinados = np.zeros((quantidade, vetores.shape[1]), dtype=np.float64)
    totais = np.zeros(quantidade, dtype=np.float64)
    np.add.at(combinados, donos, vetores * np.asarray(pesos)[:, None])
    np.add.at(totais, donos, pesos)
    if np.any(totais <= 0):
        raise ValueError("Cada candidato deve ter ao menos um bloco com conteúdo.")
    combinados /= totais[:, None]
    normas = np.linalg.norm(combinados, axis=1, keepdims=True)
    if not np.isfinite(combinados).all() or np.any(normas <= 0):
        raise ValueError("Média de blocos inválida.")
    return (combinados / normas).astype(np.float32)


def carregar_candidatos(entrada: Path) -> tuple[list[dict], str]:
    conteudo = entrada.read_bytes()
    registros = [json.loads(linha) for linha in conteudo.decode("utf-8").splitlines() if linha.strip()]
    if not registros or len({r["id"] for r in registros}) != len(registros):
        raise ValueError("Os candidatos devem conter registros com IDs únicos.")
    registros.sort(key=lambda r: r["id"])
    for registro in registros:
        for campo in ("nome_servico", "o_que_e"):
            if not isinstance(registro[campo], str) or not registro[campo].strip():
                raise ValueError(f"Campo {campo} vazio ou inválido no ID {registro['id']}.")
    return registros, hashlib.sha256(conteudo).hexdigest()


def executar(entrada: Path = ENTRADA, saida: Path = SAIDA, gerar: bool = False) -> dict:
    from transformers import AutoTokenizer

    if saida.exists():
        raise FileExistsError(f"A saída já existe: {saida}. Use outra pasta com --saida.")
    inicio = time.perf_counter()
    registros, hash_origem = carregar_candidatos(entrada)
    tokenizer = AutoTokenizer.from_pretrained(MODELO, revision=REVISAO, cache_dir=str(CACHE))
    blocos, donos, pesos, comprimentos = preparar_blocos(tokenizer, registros)
    tamanhos = [r["tokens"] for r in comprimentos]
    longos = [r["id"] for r in comprimentos if r["quantidade_blocos"] > 1]
    metadados = {
        "modelo": MODELO,
        "revisao": REVISAO,
        "sementes_selecao": list(SEMENTES),
        "orcamento_por_estrategia_repeticao": ORCAMENTO,
        "entrada": str(entrada.resolve()),
        "sha256_entrada": hash_origem,
        "formato_texto": "query: {nome_servico}\n\n{o_que_e}",
        "ordenacao": "id crescente",
        "limite_tokens": LIMITE_TOKENS,
        "quantidade": len(registros),
        "tokens_minimo": min(tamanhos),
        "tokens_maximo": max(tamanhos),
        "tokens_media": sum(tamanhos) / len(tamanhos),
        "ids_acima_limite": longos,
        "tratamento_longos": "blocos contíguos de tokens, sem sobreposição; prefixo em cada bloco",
        "agregacao": "L2 por bloco; média ponderada pelos tokens de conteúdo; L2 final",
        "quantidade_blocos": len(blocos),
        "normalizacao": "L2",
        "dispositivo": "cpu",
        "batch_size": 32,
        "ordem_processamento_blocos": "comprimento crescente, desempate por posição original; restaura ordem após inferência",
        "threads_torch": 4,
        "embeddings_gerados": False,
        "versoes": {pacote: version(pacote) for pacote in (
            "sentence-transformers", "transformers", "torch", "tokenizers", "huggingface-hub", "numpy"
        )},
        "python": platform.python_version(),
    }
    saida.mkdir(parents=True, exist_ok=False)
    (saida / "comprimentos.jsonl").write_text(
        "".join(json.dumps(r) + "\n" for r in comprimentos), encoding="utf-8"
    )
    caminho_metadados = saida / "metadados.json"
    caminho_metadados.write_text(json.dumps(metadados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"{len(registros)} candidatos; {len(longos)} acima de {LIMITE_TOKENS} tokens.", flush=True)
    print(f"Auditoria salva em {saida}", flush=True)
    if gerar:
        import numpy as np
        import torch
        from sentence_transformers import SentenceTransformer
        from tqdm import trange

        torch.set_num_threads(4)
        modelo = SentenceTransformer(MODELO, revision=REVISAO, cache_folder=str(CACHE), device="cpu")
        modelo.max_seq_length = LIMITE_TOKENS
        modelo.eval()
        # Reduz padding agrupando comprimentos semelhantes, sem alterar a associação texto/vetor.
        ordem = sorted(range(len(blocos)), key=lambda i: len(blocos[i]["input_ids"]))
        vetores_blocos = np.empty((len(blocos), 384), dtype=np.float32)
        # Usa diretamente os IDs fatiados: decodificar e retokenizar poderia alterar os limites.
        with torch.inference_mode():
            for inicio_batch in trange(0, len(blocos), 32, desc="Embeddings"):
                indices = ordem[inicio_batch:inicio_batch + 32]
                lote = tokenizer.pad([blocos[i] for i in indices], padding=True, return_tensors="pt")
                embeddings = modelo(dict(lote))["sentence_embedding"]
                vetores_blocos[indices] = torch.nn.functional.normalize(embeddings, p=2, dim=1).cpu().numpy()
        vetores = combinar_blocos(vetores_blocos, donos, pesos, len(registros))
        if vetores.shape != (len(registros), 384) or not np.isfinite(vetores).all():
            raise ValueError("Embeddings com formato ou valores inválidos.")
        if not np.allclose(np.linalg.norm(vetores, axis=1), 1.0, atol=1e-5):
            raise ValueError("Os embeddings não estão normalizados.")
        np.save(saida / "embeddings.npy", vetores, allow_pickle=False)
        (saida / "ids.json").write_text(json.dumps([r["id"] for r in registros]) + "\n", encoding="utf-8")
        metadados.update(embeddings_gerados=True, dimensoes=384,
                         duracao_segundos=time.perf_counter() - inicio,
                         sha256_embeddings=hashlib.sha256((saida / "embeddings.npy").read_bytes()).hexdigest())
        caminho_metadados.write_text(json.dumps(metadados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return metadados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=ENTRADA)
    parser.add_argument("--saida", type=Path, default=SAIDA)
    parser.add_argument("--gerar", action="store_true", help="Gera vetores, combinando blocos dos textos longos.")
    argumentos = parser.parse_args()
    executar(argumentos.entrada, argumentos.saida, argumentos.gerar)
