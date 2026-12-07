"""Avalia os seis melhores checkpoints no teste comum, sem ajustar parâmetros."""

import argparse
import csv
import json
import math
import platform
import statistics
import time
from functools import partial
from importlib.metadata import version
from pathlib import Path

import numpy as np
import torch
from torch.utils.data import DataLoader

from scripts.config import RAIZ_PROJETO
from scripts.preparar_treinamento import ESTRATEGIAS, SEMENTES, indexar
from scripts.treinar_avaliador import (
    Avaliador, avaliar, carregar_componentes, escolher_limiares, fixar_semente,
    gravar_json, ler_json, ler_jsonl, metricas, montar_lote, sha256, tokenizar,
)


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def conferir(raiz, resultados):
    """Audita todas as execuções antes de permitir a primeira inferência no teste."""
    raiz, resultados = Path(raiz), Path(resultados)
    config = ler_json(raiz / "configs/treinamento_colab_v1.json")
    modelo_config = ler_json(raiz / config["modelo_config"])
    criterios = modelo_config["criterios_na_ordem_das_labels"]
    entrada = raiz / "data/avaliacao/preparado_v1"
    manifesto = ler_json(entrada / "manifesto.json")
    exigir(manifesto["criterios_na_ordem_das_labels"] == criterios, "Ordem dos critérios do teste divergente")
    exigir(sha256(entrada / "teste.jsonl") == manifesto["arquivos"]["teste.jsonl"]["sha256"], "Teste alterado")
    teste = ler_jsonl(entrada / "teste.jsonl")
    ids = set(indexar(teste, "id_exemplo"))
    exigir(len(teste) == 200, "Esperados 200 serviços de teste")
    exigir(all(len(r["labels"]) == 3 and all(type(v) is int and v in (0, 1) for v in r["labels"])
               and isinstance(r["texto"], str) and r["texto"].strip() for r in teste), "Teste malformado")
    preparado = raiz / config["dados"]
    exigir(sha256(preparado / "manifesto.json") == manifesto["manifesto_treinamento_sha256"], "Manifesto de treinamento divergente")
    manifestot = ler_json(preparado / "manifesto.json")
    for nome, info in manifestot["arquivos"].items():
        exigir(sha256(preparado / nome) == info["sha256"], f"Dados preparados alterados: {nome}")
        exigir(not ids & set(indexar(ler_jsonl(preparado / nome), "id_exemplo")), f"Vazamento: {nome}")
    validacao = ler_jsonl(preparado / "validacao.jsonl")
    execucoes = []
    for semente in SEMENTES:
        for estrategia in ESTRATEGIAS:
            pasta = resultados / "principal" / f"semente_{semente}" / estrategia
            contrato = ler_json(pasta / "execucao.json")
            fim = ler_json(pasta / "concluida.json")
            lim = ler_json(pasta / "limiares.json")
            contexto = f"{semente}/{estrategia}"
            for documento in (contrato, fim):
                exigir((documento["modo"], documento["semente_selecao"], documento["estrategia"], documento["semente_treinamento"])
                       == ("principal", semente, estrategia, config["sementes_treinamento_por_selecao"][str(semente)]),
                       f"Identificação divergente: {contexto}")
            exigir(contrato["config_treino"] == config and contrato["config_modelo"] == modelo_config,
                   f"Configuração divergente: {contexto}")
            exigir(contrato["manifesto_sha256"] == manifesto["manifesto_treinamento_sha256"], f"Manifesto divergente: {contexto}")
            fontes = {f"semente_{semente}/{estrategia}.jsonl", "validacao.jsonl"}
            exigir(set(contrato["fontes_sha256"]) == fontes, f"Fontes divergentes: {contexto}")
            for nome, digest in contrato["fontes_sha256"].items():
                exigir(sha256(preparado / nome) == digest, f"Fonte alterada: {nome}")
            codigos = {"scripts/treinar_avaliador.py", "scripts/auditar_tokenizacao.py"}
            exigir(set(contrato["codigo_sha256"]) == codigos, f"Código sem proveniência: {contexto}")
            for nome, digest in contrato["codigo_sha256"].items():
                exigir(sha256(raiz / nome) == digest, f"Código de treinamento alterado: {nome}")
            exigir(fim["treino_servicos"] == 50 and fim["validacao_servicos"] == 200,
                   f"Tamanho incorreto: {contexto}")
            exigir(fim["teste_avaliado"] is False and fim["validacao_usada_para_ajuste"] is True,
                   f"Proveniência dos ajustes divergente: {contexto}")
            exigir(sha256(pasta / "melhor.pt") == fim["checkpoint_sha256"], f"Checkpoint alterado: {contexto}")
            exigir(lim["criterios"] == criterios and lim["origem"] == "validação do melhor checkpoint",
                   f"Origem/ordem dos limiares divergente: {contexto}")
            valores = lim["valores"]
            exigir(len(valores) == 3 and all(isinstance(v, (int, float)) and math.isfinite(v) and 0 <= v <= 1 for v in valores)
                   and valores == fim["limiares"], f"Limiares inválidos: {contexto}")
            previsoes = ler_jsonl(pasta / "previsoes_validacao.jsonl")
            por_id = indexar(previsoes, "id_exemplo")
            exigir(set(por_id) == {r["id_exemplo"] for r in validacao}, f"IDs de validação divergentes: {contexto}")
            probs = []
            for r in validacao:
                p = por_id[r["id_exemplo"]]
                exigir(p["labels"] == r["labels"], f"Rótulos de validação divergentes: {contexto}")
                exigir(len(p["probabilidades"]) == 3 and all(math.isfinite(v) and 0 <= v <= 1 for v in p["probabilidades"]),
                       f"Probabilidades inválidas: {contexto}")
                exigir(p["predicoes"] == [int(v >= t) for v, t in zip(p["probabilidades"], valores)],
                       f"Predições de validação divergentes: {contexto}")
                probs.append(p["probabilidades"])
            labels = [r["labels"] for r in validacao]
            # A única reconferência da escolha usa exclusivamente a validação.
            exigir(escolher_limiares(labels, probs, config["limiares_candidatos"]) == valores,
                   f"Limiares não correspondem à regra de validação: {contexto}")
            exigir(metricas(labels, probs, valores) == fim["metricas_validacao_limiares_ajustados"],
                   f"Métricas de validação divergentes: {contexto}")
            historico = ler_json(pasta / "historico.json")
            exigir([r["epoca"] for r in historico] == list(range(1, fim["epocas_executadas"] + 1))
                   and 1 <= len(historico) <= config["epocas_maximas"], f"Histórico inválido: {contexto}")
            melhor, epoca = float("inf"), None
            for linha in historico:
                exigir(math.isfinite(linha["loss_validacao"]), f"Loss inválida: {contexto}")
                if linha["loss_validacao"] < melhor - config["melhoria_minima_loss"]:
                    melhor, epoca = linha["loss_validacao"], linha["epoca"]
            exigir(epoca == fim["epoca_escolhida"] and math.isclose(melhor, fim["loss_validacao"], rel_tol=1e-5, abs_tol=1e-7),
                   f"Checkpoint não corresponde à escolha pela validação: {contexto}")
            execucoes.append({"semente": semente, "estrategia": estrategia, "pasta": str(pasta),
                              "contrato": contrato, "conclusao": fim, "limiares": valores,
                              "artefatos_sha256": {n: sha256(pasta / n) for n in (
                                  "execucao.json", "concluida.json", "limiares.json", "historico.json",
                                  "previsoes_validacao.jsonl", "melhor.pt")}})
    return manifesto, teste, execucoes


def resumir(resultados):
    por_par = {(r["semente"], r["estrategia"]): r for r in resultados}
    exigir(len(resultados) == len(por_par) == 6 and set(por_par) == {(s, e) for s in SEMENTES for e in ESTRATEGIAS},
           "Comparação requer os seis resultados únicos")
    pares = [{"semente": s, "aleatorio": por_par[s, "aleatorio"]["metricas"]["macro_f1"],
              "diversidade": por_par[s, "diversidade"]["metricas"]["macro_f1"],
              "delta_macro_f1": por_par[s, "diversidade"]["metricas"]["macro_f1"] - por_par[s, "aleatorio"]["metricas"]["macro_f1"]}
             for s in SEMENTES]

    def dispersao(xs):
        return {"media": statistics.mean(xs), "desvio_padrao_amostral": statistics.stdev(xs),
                "minimo": min(xs), "maximo": max(xs)}

    return {"metrica_principal": "macro_f1 entre os três critérios", "pares": pares,
            "por_estrategia": {e: dispersao([p[e] for p in pares]) for e in ESTRATEGIAS},
            "delta_diversidade_menos_aleatorio": dispersao([p["delta_macro_f1"] for p in pares]),
            "intervalo_confianca": None,
            "nota": "Três pares: análise descritiva da variação entre sementes; sem inferência de significância ou IC.",
            "custos": "Tempos de treino são do loop treino/validação; não incluem toda a sessão. Tempos humanos de anotação não disponíveis."}


def executar(raiz, resultados, saida, dispositivo="cuda", fabrica=carregar_componentes):
    raiz, saida = Path(raiz), Path(saida)
    manifesto, teste, execucoes = conferir(raiz, resultados)
    if dispositivo == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("GPU indisponível; selecione GPU no Colab ou use --cpu.")
    contrato = {"manifesto_teste_sha256": sha256(raiz / "data/avaliacao/preparado_v1/manifesto.json"),
                "teste_sha256": manifesto["arquivos"]["teste.jsonl"]["sha256"],
                "execucoes": execucoes, "codigo_avaliacao_sha256": sha256(raiz / "scripts/avaliar_teste.py"),
                "versoes": {p: version(p) for p in ("torch", "transformers", "numpy", "tokenizers", "huggingface-hub")},
                "python": platform.python_version(), "dispositivo": dispositivo,
                "gpu": torch.cuda.get_device_name(0) if dispositivo == "cuda" else None}
    if saida.exists():
        exigir((saida / "protocolo.json").exists() and ler_json(saida / "protocolo.json") == contrato,
               "Saída existente com protocolo diferente; use outra pasta")
    else:
        saida.mkdir(parents=True)
        gravar_json(saida / "protocolo.json", contrato)
    resultados_teste = []
    for e in execucoes:
        destino = saida / f"semente_{e['semente']}" / e["estrategia"]
        if (destino / "resultado.json").exists():
            r = ler_json(destino / "resultado.json")
            exigir(sha256(destino / "previsoes_teste.jsonl") == r["previsoes_sha256"], "Previsões de teste alteradas")
            ps = ler_jsonl(destino / "previsoes_teste.jsonl")
            exigir((r["semente"], r["estrategia"], r["checkpoint_sha256"], r["limiares_validacao"], r["quantidade"])
                   == (e["semente"], e["estrategia"], e["artefatos_sha256"]["melhor.pt"], e["limiares"], len(teste)),
                   "Resultado salvo incompatível com a execução")
            exigir([p["id_exemplo"] for p in ps] == [t["id_exemplo"] for t in teste]
                   and [p["labels"] for p in ps] == [t["labels"] for t in teste], "Teste salvo incompatível")
            exigir(all(len(p["probabilidades"]) == 3 and all(math.isfinite(v) and 0 <= v <= 1 for v in p["probabilidades"])
                       and p["predicoes"] == [int(v >= t) for v, t in zip(p["probabilidades"], e["limiares"])] for p in ps),
                   "Predições salvas inválidas")
            exigir(r["metricas"] == metricas([p["labels"] for p in ps], [p["probabilidades"] for p in ps], e["limiares"]),
                   "Métricas salvas divergentes")
            resultados_teste.append(r)
            continue
        fixar_semente(e["contrato"]["semente_treinamento"])
        pasta = Path(e["pasta"])
        ckpt = torch.load(pasta / "melhor.pt", map_location="cpu", weights_only=True)
        exigir(ckpt["contrato"] == e["contrato"] and ckpt["config_modelo"] == e["contrato"]["config_modelo"]
               and ckpt["epoca"] == e["conclusao"]["epoca_escolhida"]
               and math.isclose(ckpt["loss_validacao"], e["conclusao"]["loss_validacao"], rel_tol=1e-5, abs_tol=1e-7)
               and ckpt["dropout_classificador"] == e["contrato"]["config_treino"]["dropout_classificador"],
               "Metadados internos do checkpoint divergentes")
        configm = ckpt["config_modelo"]
        tokenizer, encoder = fabrica(configm, raiz / ".cache/huggingface")
        modelo = Avaliador(encoder, ckpt["dropout_classificador"])
        modelo.load_state_dict(ckpt["modelo"], strict=True)
        del ckpt
        modelo.to(dispositivo)
        dados = tokenizar(teste, tokenizer, configm["limite_tokens_bloco"])
        loader = DataLoader(dados, batch_size=e["contrato"]["config_treino"]["batch_validacao"],
                            shuffle=False, collate_fn=partial(montar_lote, pad_id=tokenizer.pad_token_id))
        if dispositivo == "cuda":
            torch.cuda.synchronize()
        inicio = time.perf_counter()
        val = avaliar(modelo, loader, dispositivo)
        if dispositivo == "cuda":
            torch.cuda.synchronize()
        tempo = time.perf_counter() - inicio
        exigir(val["ids"] == [r["id_exemplo"] for r in teste], "IDs de inferência divergentes")
        exigir(np.isfinite(val["probabilidades"]).all() and math.isfinite(val["loss"]), "Inferência não finita")
        previsoes = [{"id_exemplo": i, "labels": [int(v) for v in y], "probabilidades": p,
                      "predicoes": [int(v >= t) for v, t in zip(p, e["limiares"])]}
                     for i, y, p in zip(val["ids"], val["labels"], val["probabilidades"])]
        destino.mkdir(parents=True, exist_ok=True)
        (destino / "previsoes_teste.jsonl").write_text("".join(json.dumps(p, allow_nan=False) + "\n" for p in previsoes), encoding="utf-8")
        r = {"semente": e["semente"], "estrategia": e["estrategia"], "quantidade": len(teste),
             "criterios": configm["criterios_na_ordem_das_labels"], "limiares_validacao": e["limiares"],
             "checkpoint_sha256": e["artefatos_sha256"]["melhor.pt"], "epoca_escolhida": e["conclusao"]["epoca_escolhida"],
             "metricas": metricas(val["labels"], val["probabilidades"], e["limiares"]),
             "loss_teste": val["loss"], "tempo_inferencia_segundos": tempo,
             "tempo_treino_validacao_segundos": e["conclusao"]["tempo_treino_validacao_segundos"],
             "servicos_multiplos_blocos": sum(len(d["blocos"]) > 1 for d in dados),
             "maximo_blocos": max(len(d["blocos"]) for d in dados),
             "previsoes_sha256": sha256(destino / "previsoes_teste.jsonl"), "ajuste_no_teste": False}
        gravar_json(destino / "resultado.json", r)
        resultados_teste.append(r)
        print(f"Avaliado: {e['semente']} / {e['estrategia']}", flush=True)
        del modelo, encoder
        if dispositivo == "cuda":
            torch.cuda.empty_cache()
    resumo = resumir(resultados_teste)
    gravar_json(saida / "comparacao.json", resumo)
    campos = ["semente", "estrategia", "macro_f1", "criterio", "precisao", "revocacao", "f1", "suporte_positivo"]
    with (saida / "metricas.csv").open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=campos)
        writer.writeheader()
        for r in resultados_teste:
            for nome, m in zip(r["criterios"], r["metricas"]["por_criterio_na_ordem_config"]):
                writer.writerow({"semente": r["semente"], "estrategia": r["estrategia"], "macro_f1": r["metricas"]["macro_f1"],
                                 "criterio": nome, **{k: m[k] for k in campos[4:]}})
    return resumo


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=RAIZ_PROJETO)
    parser.add_argument("--resultados", type=Path, required=True, help="Pasta que contém principal/")
    parser.add_argument("--saida", type=Path)
    parser.add_argument("--conferir", action="store_true", help="Somente auditar; não executar inferência")
    parser.add_argument("--cpu", action="store_true")
    args = parser.parse_args()
    if args.conferir:
        _, _, execucoes = conferir(args.raiz, args.resultados)
        print(f"Conferidas {len(execucoes)} execuções; nenhuma inferência no teste executada.")
    else:
        if args.saida is None:
            parser.error("--saida é obrigatório para executar a avaliação")
        print(json.dumps(executar(args.raiz, args.resultados, args.saida,
                                 "cpu" if args.cpu else "cuda"), ensure_ascii=False, indent=2))
