"""Audita BERTimbau em treino e validação; não abre dados nem rótulos do teste."""

import argparse
import hashlib
import json
from importlib.metadata import version
from pathlib import Path

from scripts.config import RAIZ_PROJETO
from scripts.preparar_treinamento import ler


def dividir_tokens(tokenizer, texto, limite=512):
    """Preserva a sequência completa de IDs, acrescentando especiais por bloco."""
    if tokenizer.num_special_tokens_to_add(pair=False) != 2:
        raise ValueError("Esperados dois tokens especiais do BERT")
    if tokenizer.cls_token_id is None or tokenizer.sep_token_id is None:
        raise ValueError("Tokenizer sem CLS/SEP")
    capacidade = limite - 2
    if capacidade <= 0:
        raise ValueError("Limite insuficiente para conteúdo")
    conteudo = tokenizer(texto, add_special_tokens=False, truncation=False,
                         return_attention_mask=False, return_token_type_ids=False)["input_ids"]
    if not conteudo:
        raise ValueError("Texto sem tokens de conteúdo")
    blocos, pesos = [], []
    for inicio in range(0, len(conteudo), capacidade):
        parte = conteudo[inicio:inicio + capacidade]
        ids = [tokenizer.cls_token_id] + parte + [tokenizer.sep_token_id]
        blocos.append({"input_ids": ids, "attention_mask": [1] * len(ids),
                       "token_type_ids": [0] * len(ids)})
        pesos.append(len(parte))
    return blocos, pesos


def auditar(entrada, configuracao, saida, cache, offline=False):
    from transformers import AutoConfig, AutoTokenizer

    if saida.exists():
        raise FileExistsError(f"Saída existente: {saida}. Use --saida com outra pasta.")
    config = json.loads(configuracao.read_text(encoding="utf-8"))
    manifesto_path = entrada / "manifesto.json"
    manifesto = json.loads(manifesto_path.read_text(encoding="utf-8"))
    if config["criterios_na_ordem_das_labels"] != manifesto["criterios_na_ordem_das_labels"]:
        raise ValueError("Ordem dos critérios divergente")
    kwargs = {"revision": config["revisao"], "cache_dir": str(cache), "local_files_only": offline}
    modelo_config = AutoConfig.from_pretrained(config["modelo"], **kwargs)
    if modelo_config.model_type != "bert" or modelo_config.max_position_embeddings != 512:
        raise ValueError("Arquitetura ou limite diferente da configuração fixada")
    tokenizer = AutoTokenizer.from_pretrained(config["modelo"], use_fast=True, **kwargs)
    # Esta revisão BERT usa dois especiais e preserva maiúsculas/minúsculas.
    if tokenizer("", add_special_tokens=True)["input_ids"] != [tokenizer.cls_token_id, tokenizer.sep_token_id]:
        raise ValueError("Formato de especiais inesperado")
    if getattr(tokenizer, "do_lower_case", None) is not False:
        raise ValueError("Esperado tokenizer cased")
    limite = config["limite_tokens_bloco"]
    if limite != 512:
        raise ValueError("Limite diferente da configuração auditada")
    auditorias, fontes = {}, {}
    uniao_treino, ids_validacao = set(), set()
    resumo = {}
    for nome, esperado in manifesto["arquivos"].items():
        relativo = Path(nome)
        if relativo.is_absolute() or ".." in relativo.parts or nome not in {
            "validacao.jsonl", *[e["arquivo_treino"] for e in manifesto["execucoes"]]
        }:
            raise ValueError(f"Arquivo fora do escopo de treino/validação: {nome}")
        caminho = entrada / relativo
        digest = hashlib.sha256(caminho.read_bytes()).hexdigest()
        if digest != esperado["sha256"]:
            raise ValueError(f"Hash divergente: {nome}")
        registros = ler(caminho)
        if len(registros) != esperado["quantidade"]:
            raise ValueError(f"Quantidade divergente: {nome}")
        ids = [r["id_exemplo"] for r in registros]
        if len(set(ids)) != len(ids):
            raise ValueError(f"IDs duplicados: {nome}")
        fontes[nome] = digest
        medidas = []
        for registro in registros:
            blocos, pesos = dividir_tokens(tokenizer, registro["texto"], limite)
            medida = {"id_exemplo": registro["id_exemplo"], "tokens_conteudo": sum(pesos),
                      "tokens_com_especiais_sem_divisao": sum(pesos) + 2,
                      "quantidade_blocos": len(blocos),
                      "tokens_por_bloco": [len(b["input_ids"]) for b in blocos]}
            medidas.append(medida)
            if nome == "validacao.jsonl":
                ids_validacao.add(registro["id_exemplo"])
            else:
                uniao_treino.add(registro["id_exemplo"])
        comprimentos = sorted(m["tokens_com_especiais_sem_divisao"] for m in medidas)
        resumo[nome] = {
            "quantidade_servicos": len(medidas),
            "acima_de_512": sum(m["quantidade_blocos"] > 1 for m in medidas),
            "total_blocos": sum(m["quantidade_blocos"] for m in medidas),
            "tokens_minimo": comprimentos[0], "tokens_maximo": comprimentos[-1],
            "tokens_mediana": (comprimentos[(len(comprimentos)-1)//2] + comprimentos[len(comprimentos)//2]) / 2,
            "tokens_media": sum(comprimentos) / len(comprimentos),
        }
        auditorias[nome] = medidas
    if len(uniao_treino) != 241 or len(ids_validacao) != 200 or uniao_treino & ids_validacao:
        raise ValueError("Quantidade de serviços ou separação treino/validação inválida")
    metadados = {
        "configuracao": config,
        "configuracao_sha256": hashlib.sha256(configuracao.read_bytes()).hexdigest(),
        "manifesto_sha256": hashlib.sha256(manifesto_path.read_bytes()).hexdigest(),
        "fontes_sha256": fontes, "resumo": resumo,
        "tokenizer": type(tokenizer).__name__,
        "versoes": {p: version(p) for p in ("transformers", "tokenizers", "huggingface-hub")},
        "pesos_baixados_por_esta_auditoria": False, "treinamento_executado": False,
        "teste_acessado": False,
    }
    saida.mkdir(parents=True, exist_ok=False)
    for nome, medidas in auditorias.items():
        destino = saida / nome
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text("".join(json.dumps(m) + "\n" for m in medidas), encoding="utf-8")
    (saida / "metadados.json").write_text(json.dumps(metadados, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return metadados


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--entrada", type=Path, default=RAIZ_PROJETO / "data/treinamento/preparado_v1")
    parser.add_argument("--config", type=Path, default=RAIZ_PROJETO / "configs/bertimbau_base_v1.json")
    parser.add_argument("--saida", type=Path, default=RAIZ_PROJETO / "data/treinamento/auditoria_bertimbau_v1")
    parser.add_argument("--cache", type=Path, default=RAIZ_PROJETO / ".cache/huggingface")
    parser.add_argument("--offline", action="store_true")
    args = parser.parse_args()
    resultado = auditar(args.entrada, args.config, args.saida, args.cache, args.offline)
    print(json.dumps(resultado["resumo"], ensure_ascii=False, indent=2))
