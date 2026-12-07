"""Fine-tuning por serviço, com checkpoint retomável e validação comum."""

import argparse
import hashlib
import json
import math
import os
import platform
import random
import subprocess
import time
from functools import partial
from importlib.metadata import version
from pathlib import Path

os.environ.setdefault("CUBLAS_WORKSPACE_CONFIG", ":4096:8")

import numpy as np
import torch
from torch import nn
from torch.utils.data import DataLoader
from transformers import AutoModel, AutoTokenizer, get_linear_schedule_with_warmup

from scripts.auditar_tokenizacao import dividir_tokens
from scripts.config import RAIZ_PROJETO


def sha256(caminho):
    return hashlib.sha256(Path(caminho).read_bytes()).hexdigest()


def ler_json(caminho):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))


def ler_jsonl(caminho):
    return [json.loads(l) for l in Path(caminho).read_text(encoding="utf-8").splitlines()]


def gravar_json(caminho, valor):
    caminho = Path(caminho)
    temporario = caminho.with_name(caminho.name + ".tmp")
    temporario.write_text(json.dumps(valor, ensure_ascii=False, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    os.replace(temporario, caminho)


def gravar_torch(caminho, valor):
    temporario = caminho.with_name(caminho.name + ".tmp")
    torch.save(valor, temporario)
    os.replace(temporario, caminho)


def fixar_semente(semente):
    random.seed(semente)
    np.random.seed(semente)
    torch.manual_seed(semente)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(semente)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    torch.backends.cuda.matmul.allow_tf32 = False
    torch.backends.cudnn.allow_tf32 = False
    torch.use_deterministic_algorithms(True)


class Avaliador(nn.Module):
    def __init__(self, encoder, dropout=0.1):
        super().__init__()
        self.encoder = encoder
        self.dropout = nn.Dropout(dropout)
        self.classificador = nn.Linear(encoder.config.hidden_size, 3)

    def forward(self, input_ids, attention_mask, token_type_ids, donos, pesos, quantidade):
        vetores = self.encoder(input_ids=input_ids, attention_mask=attention_mask,
                               token_type_ids=token_type_ids).last_hidden_state[:, 0]
        # Até dois blocos nos dados atuais. A agregação explícita evita index_add
        # CUDA não determinístico e mantém gradientes em todos os blocos.
        servicos = []
        for i in range(quantidade):
            mascara = donos == i
            peso = pesos[mascara].to(vetores.dtype)
            servicos.append((vetores[mascara] * peso[:, None]).sum(0) / peso.sum())
        return self.classificador(self.dropout(torch.stack(servicos)))


def tokenizar(registros, tokenizer, limite):
    dados = []
    for r in registros:
        if len(r["labels"]) != 3 or any(type(v) is not int or v not in (0, 1) for v in r["labels"]):
            raise ValueError(f"Labels inválidas: {r['id_exemplo']}")
        blocos, pesos = dividir_tokens(tokenizer, r["texto"], limite)
        dados.append({"id_exemplo": r["id_exemplo"], "blocos": blocos,
                      "pesos": pesos, "labels": r["labels"]})
    return dados


def montar_lote(registros, pad_id):
    blocos, donos, pesos = [], [], []
    for dono, r in enumerate(registros):
        blocos.extend(r["blocos"])
        donos.extend([dono] * len(r["blocos"]))
        pesos.extend(r["pesos"])
    maximo = max(len(b["input_ids"]) for b in blocos)
    entrada = {}
    for campo in ("input_ids", "attention_mask", "token_type_ids"):
        pad = pad_id if campo == "input_ids" else 0
        entrada[campo] = torch.tensor([b[campo] + [pad] * (maximo - len(b[campo])) for b in blocos])
    entrada.update(donos=torch.tensor(donos), pesos=torch.tensor(pesos, dtype=torch.float32), quantidade=len(registros))
    return entrada, torch.tensor([r["labels"] for r in registros], dtype=torch.float32), [r["id_exemplo"] for r in registros]


def metricas(labels, probabilidades, limiares):
    y = np.asarray(labels, dtype=int)
    pred = np.asarray(probabilidades) >= np.asarray(limiares)
    criterios = []
    for i in range(3):
        tp = int(((y[:, i] == 1) & pred[:, i]).sum())
        fp = int(((y[:, i] == 0) & pred[:, i]).sum())
        fn = int(((y[:, i] == 1) & ~pred[:, i]).sum())
        criterios.append({"precisao": tp / (tp + fp) if tp + fp else 0.0,
                          "revocacao": tp / (tp + fn) if tp + fn else 0.0,
                          "f1": 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0,
                          "tp": tp, "fp": fp, "fn": fn, "suporte_positivo": int(y[:, i].sum())})
    return {"macro_f1": sum(c["f1"] for c in criterios) / 3, "por_criterio_na_ordem_config": criterios}


def escolher_limiares(labels, probabilidades, candidatos):
    y, p = np.asarray(labels), np.asarray(probabilidades)
    resultado = []
    for i in range(3):
        if len(np.unique(y[:, i])) < 2:
            resultado.append(0.5)
            continue
        def chave(t):
            pred = p[:, i] >= t
            tp = int(((y[:, i] == 1) & pred).sum())
            fp = int(((y[:, i] == 0) & pred).sum())
            fn = int(((y[:, i] == 1) & ~pred).sum())
            f1 = 2 * tp / (2 * tp + fp + fn) if 2 * tp + fp + fn else 0.0
            return (f1, -round(abs(t - 0.5), 8), t)
        resultado.append(max(candidatos, key=chave))
    return resultado


@torch.no_grad()
def avaliar(modelo, loader, dispositivo):
    modelo.eval()
    total, quantidade, labels, probs, ids = 0.0, 0, [], [], []
    for entradas, y, identificadores in loader:
        entradas = {k: v.to(dispositivo) if torch.is_tensor(v) else v for k, v in entradas.items()}
        logits = modelo(**entradas)
        loss = nn.functional.binary_cross_entropy_with_logits(logits, y.to(dispositivo))
        total += loss.item() * len(y)
        quantidade += len(y)
        labels.extend(y.tolist())
        probs.extend(logits.sigmoid().cpu().tolist())
        ids.extend(identificadores)
    return {"loss": total / quantidade, "labels": labels, "probabilidades": probs, "ids": ids}


def treinar_epoca(modelo, loader, otimizador, scheduler, dispositivo, acumulacao, max_norm):
    modelo.train()
    otimizador.zero_grad(set_to_none=True)
    total, quantidade, passos = 0.0, 0, 0
    for indice, (entradas, y, _) in enumerate(loader):
        # Normaliza pela quantidade real de serviços na janela de acumulação,
        # incluindo a última janela incompleta de cada época.
        inicio = (indice // acumulacao) * acumulacao * loader.batch_size
        tamanho_janela = min(acumulacao * loader.batch_size, len(loader.dataset) - inicio)
        entradas = {k: v.to(dispositivo) if torch.is_tensor(v) else v for k, v in entradas.items()}
        logits = modelo(**entradas)
        loss = nn.functional.binary_cross_entropy_with_logits(logits, y.to(dispositivo))
        if not torch.isfinite(loss):
            raise FloatingPointError("Perda não finita")
        (loss * len(y) / tamanho_janela).backward()
        total += loss.item() * len(y)
        quantidade += len(y)
        if (indice + 1) % acumulacao == 0 or indice + 1 == len(loader):
            nn.utils.clip_grad_norm_(modelo.parameters(), max_norm)
            otimizador.step()
            scheduler.step()
            otimizador.zero_grad(set_to_none=True)
            passos += 1
    return total / quantidade, passos


def estado_rng():
    return {"python": random.getstate(), "numpy": np.random.get_state(),
            "torch": torch.get_rng_state(),
            "cuda": torch.cuda.get_rng_state_all() if torch.cuda.is_available() else []}


def restaurar_rng(estado):
    random.setstate(estado["python"])
    np.random.set_state(estado["numpy"])
    torch.set_rng_state(estado["torch"])
    if estado["cuda"]:
        torch.cuda.set_rng_state_all(estado["cuda"])


def carregar_componentes(config_modelo, cache):
    kwargs = {"revision": config_modelo["revisao"], "cache_dir": str(cache)}
    tokenizer = AutoTokenizer.from_pretrained(config_modelo["modelo"], use_fast=True, **kwargs)
    encoder = AutoModel.from_pretrained(config_modelo["modelo"], add_pooling_layer=False,
                                       attn_implementation="eager", **kwargs)
    return tokenizer, encoder


def executar(raiz, saida, semente, estrategia, modo="principal", retomar=False,
             dispositivo="cuda", fabrica=carregar_componentes):
    raiz, saida = Path(raiz), Path(saida)
    if dispositivo == "cuda" and not torch.cuda.is_available():
        raise RuntimeError("GPU indisponível. No Colab, altere o tipo de ambiente para GPU.")
    config_path = raiz / "configs/treinamento_colab_v1.json"
    config = ler_json(config_path)
    config_modelo = ler_json(raiz / config["modelo_config"])
    entrada = raiz / config["dados"]
    manifesto = ler_json(entrada / "manifesto.json")
    if manifesto["criterios_na_ordem_das_labels"] != config_modelo["criterios_na_ordem_das_labels"]:
        raise ValueError("Ordem dos rótulos incompatível")
    if not any(e["semente_selecao"] == semente and e["estrategia"] == estrategia for e in manifesto["execucoes"]):
        raise ValueError("Execução inexistente no manifesto")
    nome = f"semente_{semente}/{estrategia}.jsonl"
    for arquivo in (nome, "validacao.jsonl"):
        if sha256(entrada / arquivo) != manifesto["arquivos"][arquivo]["sha256"]:
            raise ValueError(f"Dados alterados: {arquivo}")
    treino, validacao = ler_jsonl(entrada / nome), ler_jsonl(entrada / "validacao.jsonl")
    if len(treino) != 50 or len(validacao) != 200:
        raise ValueError("Esperados 50 serviços de treino e 200 de validação")
    if {r["id_exemplo"] for r in treino} & {r["id_exemplo"] for r in validacao}:
        raise ValueError("Vazamento entre treino e validação")
    epocas = config["epocas_maximas"]
    if modo == "ensaio":
        treino = treino[:config["ensaio"]["treino_servicos"]]
        validacao = validacao[:config["ensaio"]["validacao_servicos"]]
        epocas = config["ensaio"]["epocas"]
    semente_treino = config["sementes_treinamento_por_selecao"][str(semente)]
    versoes = {p: version(p) for p in ("torch", "transformers", "numpy", "tokenizers", "huggingface-hub")}
    contrato = {"config_treino": config, "config_modelo": config_modelo,
                "manifesto_sha256": sha256(entrada / "manifesto.json"),
                "fontes_sha256": {a: sha256(entrada / a) for a in (nome, "validacao.jsonl")},
                "codigo_sha256": {a: sha256(raiz / a) for a in ("scripts/treinar_avaliador.py", "scripts/auditar_tokenizacao.py")},
                "semente_selecao": semente, "semente_treinamento": semente_treino,
                "estrategia": estrategia, "modo": modo, "versoes": versoes,
                "dispositivo": dispositivo,
                "gpu": torch.cuda.get_device_name(0) if dispositivo == "cuda" else None}
    pasta = saida / modo / f"semente_{semente}" / estrategia
    contrato_path = pasta / "execucao.json"
    if pasta.exists():
        if not retomar:
            raise FileExistsError(f"Execução existente: {pasta}. Use --retomar.")
        if not contrato_path.exists() or ler_json(contrato_path) != contrato:
            raise ValueError("Configuração, dados, código ou ambiente mudaram; use uma nova saída")
        if (pasta / "concluida.json").exists():
            print(f"Já concluída: {pasta}", flush=True)
            return ler_json(pasta / "concluida.json")
    else:
        pasta.mkdir(parents=True)
        gravar_json(contrato_path, contrato)
        (pasta / "pip_freeze.txt").write_text(subprocess.check_output(
            [os.sys.executable, "-m", "pip", "freeze"], text=True), encoding="utf-8")
        gravar_json(pasta / "ambiente.json", {"python": platform.python_version(),
                    "plataforma": platform.platform(), "cuda": torch.version.cuda, "versoes": versoes})
    fixar_semente(semente_treino)
    tokenizer, encoder = fabrica(config_modelo, raiz / ".cache/huggingface")
    modelo = Avaliador(encoder, config["dropout_classificador"]).to(dispositivo)
    dados_treino = tokenizar(treino, tokenizer, config_modelo["limite_tokens_bloco"])
    dados_validacao = tokenizar(validacao, tokenizer, config_modelo["limite_tokens_bloco"])
    collate = partial(montar_lote, pad_id=tokenizer.pad_token_id)
    loader_val = DataLoader(dados_validacao, batch_size=config["batch_validacao"], collate_fn=collate)
    # Não aplica weight decay em vieses ou parâmetros de normalização.
    decay, sem_decay = [], []
    for _, p in modelo.named_parameters():
        (sem_decay if p.ndim < 2 else decay).append(p)
    otimizador = torch.optim.AdamW(
        [{"params": decay, "weight_decay": config["weight_decay"]},
         {"params": sem_decay, "weight_decay": 0.0}],
        lr=config["taxa_aprendizado"], betas=tuple(config["adam_betas"]), eps=config["adam_eps"])
    passos_epoca = math.ceil(math.ceil(len(treino) / config["batch_servicos"]) / config["acumulacao_gradientes"])
    horizonte = passos_epoca * epocas
    scheduler = get_linear_schedule_with_warmup(otimizador, int(horizonte * config["warmup_fracao"]), horizonte)
    inicio_epoca, melhor, sem_melhora, historico, tempo_anterior = 1, float("inf"), 0, [], 0.0
    ultimo = pasta / "ultimo.pt"
    if ultimo.exists():
        # Somente checkpoints locais desta execução, gerados por este script.
        ckpt = torch.load(ultimo, map_location="cpu", weights_only=False)
        modelo.load_state_dict(ckpt["modelo"])
        otimizador.load_state_dict(ckpt["otimizador"])
        for estado in otimizador.state.values():
            for k, v in estado.items():
                if torch.is_tensor(v):
                    estado[k] = v.to(dispositivo)
        scheduler.load_state_dict(ckpt["scheduler"])
        inicio_epoca, melhor, sem_melhora = ckpt["epoca"] + 1, ckpt["melhor_loss"], ckpt["sem_melhora"]
        historico, tempo_anterior = ckpt["historico"], ckpt["tempo_segundos"]
        restaurar_rng(ckpt["rng"])
        del ckpt
    inicio = time.perf_counter()
    if dispositivo == "cuda":
        torch.cuda.reset_peak_memory_stats()
    for epoca in range(inicio_epoca, epocas + 1):
        if sem_melhora >= config["paciencia"]:
            break
        inicio_tempo_epoca = time.perf_counter()
        generator = torch.Generator().manual_seed(semente_treino + epoca)
        loader = DataLoader(dados_treino, batch_size=config["batch_servicos"], shuffle=True,
                            generator=generator, collate_fn=collate)
        loss, passos = treinar_epoca(modelo, loader, otimizador, scheduler, dispositivo,
                                    config["acumulacao_gradientes"], config["max_grad_norm"])
        val = avaliar(modelo, loader_val, dispositivo)
        if not math.isfinite(val["loss"]):
            raise FloatingPointError("Perda de validação não finita")
        linha = {"epoca": epoca, "loss_treino": loss, "loss_validacao": val["loss"],
                 "macro_f1_validacao_limiar_05": metricas(val["labels"], val["probabilidades"], [0.5] * 3)["macro_f1"],
                 "passos_otimizador": passos, "lr_proxima_epoca": scheduler.get_last_lr()[0],
                 "tempo_segundos": time.perf_counter() - inicio_tempo_epoca}
        historico.append(linha)
        if val["loss"] < melhor - config["melhoria_minima_loss"]:
            melhor, sem_melhora = val["loss"], 0
            gravar_torch(pasta / "melhor.pt", {"modelo": modelo.state_dict(), "epoca": epoca,
                         "loss_validacao": melhor, "config_modelo": config_modelo,
                         "dropout_classificador": config["dropout_classificador"], "contrato": contrato})
        else:
            sem_melhora += 1
        # Checkpoint por época inclui otimizador, scheduler e RNG para retomada.
        gravar_torch(ultimo, {"modelo": modelo.state_dict(), "otimizador": otimizador.state_dict(),
                     "scheduler": scheduler.state_dict(), "rng": estado_rng(), "epoca": epoca,
                     "melhor_loss": melhor, "sem_melhora": sem_melhora, "historico": historico,
                     "tempo_segundos": tempo_anterior + time.perf_counter() - inicio})
        gravar_json(pasta / "historico.json", historico)
        print(json.dumps(linha), flush=True)
    melhor_ckpt = torch.load(pasta / "melhor.pt", map_location="cpu", weights_only=True)
    modelo.load_state_dict(melhor_ckpt["modelo"])
    val = avaliar(modelo, loader_val, dispositivo)
    limiares = escolher_limiares(val["labels"], val["probabilidades"], config["limiares_candidatos"])
    gravar_json(pasta / "limiares.json", {"criterios": config_modelo["criterios_na_ordem_das_labels"],
                "valores": limiares, "origem": "validação do melhor checkpoint"})
    conteudo = "".join(json.dumps({"id_exemplo": i, "labels": y, "probabilidades": p,
                "predicoes": [int(v >= t) for v, t in zip(p, limiares)]}) + "\n"
                for i, y, p in zip(val["ids"], val["labels"], val["probabilidades"]))
    (pasta / "previsoes_validacao.jsonl").write_text(conteudo, encoding="utf-8")
    resultado = {"modo": modo, "semente_selecao": semente, "semente_treinamento": semente_treino,
                 "estrategia": estrategia, "epoca_escolhida": melhor_ckpt["epoca"],
                 "epocas_executadas": len(historico), "loss_validacao": val["loss"],
                 "metricas_validacao_limiar_05": metricas(val["labels"], val["probabilidades"], [0.5] * 3),
                 "metricas_validacao_limiares_ajustados": metricas(val["labels"], val["probabilidades"], limiares),
                 "limiares": limiares, "treino_servicos": len(treino), "validacao_servicos": len(validacao),
                 "tempo_treino_validacao_segundos": tempo_anterior + time.perf_counter() - inicio,
                 "pico_memoria_gpu_bytes_segmento_atual": torch.cuda.max_memory_allocated() if dispositivo == "cuda" else None,
                 "checkpoint_sha256": sha256(pasta / "melhor.pt"),
                 "teste_avaliado": False, "validacao_usada_para_ajuste": True}
    gravar_json(pasta / "concluida.json", resultado)
    print(f"Concluído: {pasta}", flush=True)
    return resultado


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raiz", type=Path, default=RAIZ_PROJETO)
    parser.add_argument("--saida", type=Path, required=True)
    parser.add_argument("--semente", type=int, choices=(67, 42, 69), required=True)
    parser.add_argument("--estrategia", choices=("aleatorio", "diversidade"), required=True)
    parser.add_argument("--modo", choices=("ensaio", "principal"), default="ensaio")
    parser.add_argument("--retomar", action="store_true")
    parser.add_argument("--cpu", action="store_true", help="Somente para verificação local; execução principal usa GPU")
    args = parser.parse_args()
    executar(args.raiz, args.saida, args.semente, args.estrategia, args.modo, args.retomar,
             "cpu" if args.cpu else "cuda")
