"""Confere o ZIP leve contra os dados/código locais e recalcula a validação."""

import argparse
import hashlib
import json
import math
import statistics
import zipfile
from pathlib import Path

from scripts.config import RAIZ_PROJETO
from scripts.exportar_resultados import LEVE


def hash_arquivo(caminho):
    return hashlib.sha256(caminho.read_bytes()).hexdigest()


def exigir(condicao, mensagem):
    if not condicao:
        raise ValueError(mensagem)


def medidas(labels, probabilidades, limiares):
    criterios = []
    for i in range(3):
        pares = [(y[i], p[i] >= limiares[i]) for y, p in zip(labels, probabilidades)]
        tp = sum(y == 1 and p for y, p in pares)
        fp = sum(y == 0 and p for y, p in pares)
        fn = sum(y == 1 and not p for y, p in pares)
        criterios.append({"precisao": tp / (tp + fp) if tp + fp else 0.0,
                          "revocacao": tp / (tp + fn) if tp + fn else 0.0,
                          "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
                          "tp": tp, "fp": fp, "fn": fn,
                          "suporte_positivo": sum(y == 1 for y, _ in pares)})
    return {"macro_f1": statistics.mean(c["f1"] for c in criterios),
            "por_criterio_na_ordem_config": criterios}


def conferir_medidas(esperado, observado, contexto):
    exigir(math.isclose(esperado["macro_f1"], observado["macro_f1"], abs_tol=1e-12), contexto)
    exigir(len(observado["por_criterio_na_ordem_config"]) == 3, contexto)
    for a, b in zip(esperado["por_criterio_na_ordem_config"], observado["por_criterio_na_ordem_config"]):
        for chave, valor in a.items():
            exigir(math.isclose(valor, b[chave], abs_tol=1e-12), f"{contexto}: {chave}")


def verificar(pacote, raiz=RAIZ_PROJETO):
    raiz, pacote = Path(raiz), Path(pacote)
    config = json.loads((raiz / "configs/treinamento_colab_v1.json").read_text())
    modelo_config = json.loads((raiz / config["modelo_config"]).read_text())
    preparados = raiz / config["dados"]
    manifesto_local = json.loads((preparados / "manifesto.json").read_text())
    validacao = [json.loads(l) for l in (preparados / "validacao.jsonl").read_text().splitlines()]
    bases = [f"principal/semente_{s}/{e}" for s in (67, 42, 69) for e in ("aleatorio", "diversidade")]
    linhas, ambientes = [], []
    with zipfile.ZipFile(pacote) as z:
        exigir(z.testzip() is None, "CRC inválido no ZIP")
        exigir(len(z.namelist()) == len(set(z.namelist())), "Nomes repetidos no ZIP")
        exportacao = json.loads(z.read("exportacao_manifesto.json"))
        exigir(exportacao["tipo"] == "resultados_leves", "Esperado ZIP leve")
        exigir(set(exportacao["concluidas"]) == set(bases) and not exportacao["faltantes"], "Execuções faltantes")
        exigir(exportacao["teste_avaliado"] is False, "Pacote já contém avaliação de teste")
        esperados = {f"{b}/{a}" for b in bases for a in LEVE}
        esperados.update(f"{b}/salvamento.json" for b in bases if f"{b}/salvamento.json" in z.namelist())
        exigir(set(exportacao["arquivos_sha256"]) == esperados, "Lista de arquivos divergente")
        exigir(set(z.namelist()) == esperados | {"exportacao_manifesto.json"}, "Arquivos extras/ausentes")
        for nome, digest in exportacao["arquivos_sha256"].items():
            exigir(hashlib.sha256(z.read(nome)).hexdigest() == digest, f"Hash inválido: {nome}")
        for s in (67, 42, 69):
            for estrategia in ("aleatorio", "diversidade"):
                base = f"principal/semente_{s}/{estrategia}/"

                def carregar(nome):
                    return json.loads(z.read(base + nome))

                contrato, resultado = carregar("execucao.json"), carregar("concluida.json")
                ambiente, historico, limiares = carregar("ambiente.json"), carregar("historico.json"), carregar("limiares.json")
                contexto = f"{s}/{estrategia}"
                exigir(contrato["config_treino"] == config, f"Configuração de treino diferente: {contexto}")
                exigir(contrato["config_modelo"] == modelo_config, f"Modelo diferente: {contexto}")
                exigir(contrato["manifesto_sha256"] == hash_arquivo(preparados / "manifesto.json"), f"Manifesto alterado: {contexto}")
                for nome, digest in contrato["codigo_sha256"].items():
                    exigir(hash_arquivo(raiz / nome) == digest, f"Código diferente: {nome}, {contexto}")
                treino_nome = f"semente_{s}/{estrategia}.jsonl"
                exigir(set(contrato["fontes_sha256"]) == {treino_nome, "validacao.jsonl"}, contexto)
                for nome, digest in contrato["fontes_sha256"].items():
                    exigir(digest == manifesto_local["arquivos"][nome]["sha256"] == hash_arquivo(preparados / nome), f"Dados diferentes: {contexto}")
                for registro in (contrato, resultado):
                    exigir((registro["modo"], registro["semente_selecao"], registro["estrategia"], registro["semente_treinamento"]) ==
                           ("principal", s, estrategia, config["sementes_treinamento_por_selecao"][str(s)]), contexto)
                exigir(resultado["treino_servicos"] == 50 and resultado["validacao_servicos"] == 200, contexto)
                exigir(resultado["teste_avaliado"] is False and resultado["validacao_usada_para_ajuste"] is True, contexto)
                exigir(ambiente["versoes"] == contrato["versoes"], f"Versões divergentes: {contexto}")
                ambientes.append((contrato["gpu"], contrato["dispositivo"], contrato["versoes"], ambiente["python"], ambiente["cuda"]))
                exigir(limiares["criterios"] == modelo_config["criterios_na_ordem_das_labels"], contexto)
                exigir(limiares["valores"] == resultado["limiares"] and len(resultado["limiares"]) == 3, contexto)
                exigir(all(t in config["limiares_candidatos"] for t in resultado["limiares"]), contexto)
                exigir([h["epoca"] for h in historico] == list(range(1, resultado["epocas_executadas"] + 1)), f"Histórico incompleto: {contexto}")
                exigir(len(historico) <= config["epocas_maximas"], contexto)
                melhor_loss, melhor_epoca, sem_melhora = float("inf"), None, 0
                for h in historico:
                    exigir(sem_melhora < config["paciencia"], f"Treino após parada: {contexto}")
                    exigir(all(math.isfinite(h[k]) for k in ("loss_treino", "loss_validacao", "tempo_segundos")), contexto)
                    exigir(h["passos_otimizador"] == 7, contexto)
                    if h["loss_validacao"] < melhor_loss - config["melhoria_minima_loss"]:
                        melhor_loss, melhor_epoca, sem_melhora = h["loss_validacao"], h["epoca"], 0
                    else:
                        sem_melhora += 1
                exigir(melhor_epoca == resultado["epoca_escolhida"], f"Checkpoint incompatível com regra: {contexto}")
                exigir(math.isclose(melhor_loss, resultado["loss_validacao"], abs_tol=1e-7), f"Loss divergente: {contexto}")
                exigir(len(historico) == config["epocas_maximas"] or sem_melhora == config["paciencia"], f"Parada antecipada irregular: {contexto}")
                previsoes = [json.loads(l) for l in z.read(base + "previsoes_validacao.jsonl").decode().splitlines()]
                exigir(len(previsoes) == len(validacao) == 200, contexto)
                for p, original in zip(previsoes, validacao):
                    exigir(p["id_exemplo"] == original["id_exemplo"] and p["labels"] == original["labels"], f"IDs/labels de validação divergentes: {contexto}")
                    exigir(len(p["probabilidades"]) == 3 and all(math.isfinite(v) and 0 <= v <= 1 for v in p["probabilidades"]), contexto)
                    exigir(p["predicoes"] == [int(v >= t) for v, t in zip(p["probabilidades"], resultado["limiares"])], contexto)
                labels, probabilidades = [p["labels"] for p in previsoes], [p["probabilidades"] for p in previsoes]
                for valores, chave in (([0.5] * 3, "metricas_validacao_limiar_05"),
                                       (resultado["limiares"], "metricas_validacao_limiares_ajustados")):
                    conferir_medidas(medidas(labels, probabilidades, valores), resultado[chave], f"Métricas: {contexto}")
                for i in range(3):
                    if len({y[i] for y in labels}) < 2:
                        escolhido = 0.5
                    else:
                        def chave(t):
                            ts = [0.5] * 3
                            ts[i] = t
                            f1 = medidas(labels, probabilidades, ts)["por_criterio_na_ordem_config"][i]["f1"]
                            return f1, -round(abs(t - 0.5), 8), t
                        escolhido = max(config["limiares_candidatos"], key=chave)
                    exigir(escolhido == resultado["limiares"][i], f"Limiar não segue regra: {contexto}")
                linhas.append({"semente": s, "estrategia": estrategia,
                               "epoca_escolhida": melhor_epoca, "epocas_executadas": len(historico),
                               "macro_f1_validacao": resultado["metricas_validacao_limiares_ajustados"]["macro_f1"],
                               "macro_f1_validacao_limiar_05": resultado["metricas_validacao_limiar_05"]["macro_f1"],
                               "metricas_por_criterio": resultado["metricas_validacao_limiares_ajustados"]["por_criterio_na_ordem_config"],
                               "limiares": resultado["limiares"],
                               "tempo_registrado_segundos": resultado["tempo_treino_validacao_segundos"],
                               "checkpoint_sha256_declarado": resultado["checkpoint_sha256"]})
    exigir(all(a == ambientes[0] for a in ambientes), "Ambientes diferentes entre execuções")
    resumo = {}
    for estrategia in ("aleatorio", "diversidade"):
        valores = [r["macro_f1_validacao"] for r in linhas if r["estrategia"] == estrategia]
        resumo[estrategia] = {"media_macro_f1_validacao": statistics.mean(valores),
                             "desvio_padrao_amostral": statistics.stdev(valores)}
    diferencas = []
    for s in (67, 42, 69):
        par = {r["estrategia"]: r["macro_f1_validacao"] for r in linhas if r["semente"] == s}
        diferencas.append({"semente": s, "delta_f1_validacao": par["diversidade"] - par["aleatorio"]})
    return {"verificacao": "aprovada", "arquivo": str(pacote.relative_to(raiz)) if pacote.is_relative_to(raiz) else str(pacote),
            "sha256_zip": hash_arquivo(pacote), "quantidade_arquivos": len(esperados) + 1,
            "quantidade_execucoes": len(linhas), "ambiente_comum": {"gpu": ambientes[0][0], "dispositivo": ambientes[0][1],
            "versoes": ambientes[0][2], "python": ambientes[0][3], "cuda": ambientes[0][4]},
            "resultados": linhas, "resumo_validacao": resumo, "diferencas_pareadas": diferencas,
            "media_delta_f1_validacao": statistics.mean(d["delta_f1_validacao"] for d in diferencas),
            "checkpoint_fisico_conferido_localmente": False, "teste_avaliado": False,
            "limitacoes": ["ZIP leve não inclui modelos: hashes dos checkpoints são declarados pelo exportador do Colab",
                           "Validação usada para checkpoint e limiares; não é avaliação final independente",
                           "Tempos incluem operações de salvamento e validação, e variam com I/O do Drive e recuperação local"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pacote", type=Path)
    parser.add_argument("--saida", type=Path, default=RAIZ_PROJETO / "data/retorno_colab/verificacao_resultados.json")
    args = parser.parse_args()
    resultado = verificar(args.pacote.resolve())
    if args.saida.exists():
        exigir(json.loads(args.saida.read_text()) == resultado, "Relatório existente difere; use --saida com outro caminho")
    else:
        args.saida.write_text(json.dumps(resultado, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: resultado[k] for k in ("verificacao", "quantidade_execucoes", "resumo_validacao", "media_delta_f1_validacao")}, indent=2))
