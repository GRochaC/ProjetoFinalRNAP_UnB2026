import json
import shutil
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import torch
from transformers import BertConfig, BertModel

from scripts.avaliar_teste import conferir, executar, resumir
from scripts.config import RAIZ_PROJETO
from scripts.empacotar_teste_colab import criar_notebook, empacotar
from scripts.preparar_teste import preparar
from scripts.treinar_avaliador import (
    executar as treinar, gravar_json, ler_json, ler_jsonl, metricas, sha256,
)


class TokenizerTeste:
    cls_token_id, sep_token_id, pad_token_id = 1, 2, 0

    def num_special_tokens_to_add(self, pair=False):
        return 2

    def __call__(self, texto, **kwargs):
        return {"input_ids": [3 + len(p) % 25 for p in texto.split()]}


def fabrica(config, cache):
    c = BertConfig(vocab_size=32, hidden_size=8, num_hidden_layers=1,
                   num_attention_heads=2, intermediate_size=16)
    c._attn_implementation = "eager"
    return TokenizerTeste(), BertModel(c, add_pooling_layer=False)


class TestAvaliacao(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)

    def test_preparacao_real_e_pacote_separado_sem_pesos(self):
        with tempfile.TemporaryDirectory() as temp:
            destino = Path(temp) / "teste"
            manifesto = preparar(saida=destino)
            registros = ler_jsonl(destino / "teste.jsonl")
            self.assertEqual(len(registros), 200)
            self.assertFalse(manifesto["teste_avaliado"])
            self.assertEqual(manifesto, ler_json(RAIZ_PROJETO / "data/avaliacao/preparado_v1/manifesto.json"))
            with self.assertRaises(FileExistsError):
                preparar(saida=destino)
            pacote = Path(temp) / "pacote.zip"
            empacotar(pacote)
            with zipfile.ZipFile(pacote) as z:
                m = json.loads(z.read("pacote_manifesto.json"))
                self.assertTrue(m["inclui_teste"])
                self.assertFalse(m["inclui_pesos"])
                self.assertFalse(any(n.endswith(".pt") or "/anotacoes/" in n for n in z.namelist()))
                for nome, digest in m["arquivos_sha256"].items():
                    import hashlib
                    self.assertEqual(hashlib.sha256(z.read(nome)).hexdigest(), digest)
                self.assertEqual(z.read("scripts/treinar_avaliador.py"), (RAIZ_PROJETO / "scripts/treinar_avaliador.py").read_bytes())
            nb = criar_notebook(Path(temp) / "teste.ipynb")
            for c in nb["cells"]:
                if c["cell_type"] == "code":
                    compile("".join(c["source"]), "notebook", "exec")
                    self.assertEqual(c["outputs"], [])

    def montar_experimento(self, pasta):
        raiz = pasta / "projeto"
        for nome in ("scripts/treinar_avaliador.py", "scripts/auditar_tokenizacao.py", "scripts/avaliar_teste.py",
                     "configs/treinamento_colab_v1.json", "configs/bertimbau_base_v1.json"):
            destino = raiz / nome
            destino.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(RAIZ_PROJETO / nome, destino)
        configp = raiz / "configs/treinamento_colab_v1.json"
        config = ler_json(configp)
        config["epocas_maximas"] = 1
        gravar_json(configp, config)
        treino = raiz / config["dados"]
        treino.mkdir(parents=True)

        def dados(inicio, n):
            return [{"id_exemplo": i, "texto": "serviço exemplo", "labels": [i % 2, (i // 2) % 2, i % 3 == 0 and 1 or 0]}
                    for i in range(inicio, inicio + n)]

        arquivos = {"validacao.jsonl": dados(1000, 200)}
        for s in (67, 42, 69):
            for e in ("aleatorio", "diversidade"):
                arquivos[f"semente_{s}/{e}.jsonl"] = dados(0, 50)
        manifesto = {"criterios_na_ordem_das_labels": ler_json(raiz / config["modelo_config"])["criterios_na_ordem_das_labels"],
                     "execucoes": [{"semente_selecao": s, "estrategia": e} for s in (67, 42, 69) for e in ("aleatorio", "diversidade")],
                     "arquivos": {}}
        for nome, rs in arquivos.items():
            p = treino / nome
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(json.dumps(r) + "\n" for r in rs))
            manifesto["arquivos"][nome] = {"sha256": sha256(p), "quantidade": len(rs)}
        gravar_json(treino / "manifesto.json", manifesto)
        teste = raiz / "data/avaliacao/preparado_v1"
        teste.mkdir(parents=True)
        registros = dados(2000, 200)
        registros[0]["texto"] = "palavra " * 511
        (teste / "teste.jsonl").write_text("".join(json.dumps(r) + "\n" for r in registros))
        gravar_json(teste / "manifesto.json", {"criterios_na_ordem_das_labels": manifesto["criterios_na_ordem_das_labels"],
                    "manifesto_treinamento_sha256": sha256(treino / "manifesto.json"),
                    "arquivos": {"teste.jsonl": {"sha256": sha256(teste / "teste.jsonl")}}})
        resultados = pasta / "treinos"
        for s in (67, 42, 69):
            for e in ("aleatorio", "diversidade"):
                treinar(raiz, resultados, s, e, dispositivo="cpu", fabrica=fabrica)
        return raiz, resultados

    def test_fluxo_completo_limiares_fixos_retomada_e_recusas(self):
        with tempfile.TemporaryDirectory() as temp:
            pasta = Path(temp)
            raiz, resultados = self.montar_experimento(pasta)
            _, _, execucoes = conferir(raiz, resultados)
            self.assertEqual(len(execucoes), 6)
            saida = pasta / "avaliacao"
            # Interrompe no segundo modelo e verifica reutilização do primeiro.
            chamadas = 0

            def interromper(config, cache):
                nonlocal chamadas
                chamadas += 1
                if chamadas == 2:
                    raise RuntimeError("interrupção simulada")
                return fabrica(config, cache)

            with self.assertRaisesRegex(RuntimeError, "simulada"):
                executar(raiz, resultados, saida, "cpu", fabrica=interromper)
            salvo = saida / "semente_67/aleatorio/previsoes_teste.jsonl"
            hash_primeiro = sha256(salvo)
            resumo = executar(raiz, resultados, saida, "cpu", fabrica=fabrica)
            self.assertEqual(hash_primeiro, sha256(salvo))
            self.assertEqual(len(resumo["pares"]), 3)
            self.assertEqual(len((saida / "metricas.csv").read_text().splitlines()), 19)
            self.assertEqual(resumo["delta_diversidade_menos_aleatorio"]["media"], 0)
            for e in execucoes:
                destino = saida / f"semente_{e['semente']}" / e["estrategia"]
                r = ler_json(destino / "resultado.json")
                previsoes = ler_jsonl(destino / "previsoes_teste.jsonl")
                self.assertEqual(len(previsoes), 200)
                self.assertEqual(r["limiares_validacao"], e["limiares"])
                self.assertFalse(r["ajuste_no_teste"])
                self.assertEqual(r["servicos_multiplos_blocos"], 1)
                self.assertEqual(r["maximo_blocos"], 2)
                self.assertEqual(r["metricas"], metricas([p["labels"] for p in previsoes], [p["probabilidades"] for p in previsoes], e["limiares"]))
            with patch("scripts.avaliar_teste.carregar_componentes", side_effect=AssertionError("não carregar")):
                self.assertEqual(resumo, executar(raiz, resultados, saida, "cpu"))
            primeira = Path(execucoes[0]["pasta"])
            fim = primeira / "concluida.json"
            conteudo_fim = fim.read_bytes()
            fim.unlink()
            with self.assertRaises(FileNotFoundError):
                conferir(raiz, resultados)
            fim.write_bytes(conteudo_fim)
            lp = primeira / "limiares.json"
            original = lp.read_bytes()
            lim = ler_json(lp)
            lim["valores"][0] = 0.99
            gravar_json(lp, lim)
            with self.assertRaisesRegex(ValueError, "Limiares inválidos"):
                conferir(raiz, resultados)
            lp.write_bytes(original)
            ckpt = primeira / "melhor.pt"
            with ckpt.open("ab") as f:
                f.write(b"alterado")
            with self.assertRaisesRegex(ValueError, "Checkpoint alterado"):
                conferir(raiz, resultados)

    def test_diferencas_pareadas_e_desvio_amostral(self):
        resultados = [{"semente": s, "estrategia": e, "metricas": {"macro_f1": v}}
                      for s, a, d in ((67, 0.2, 0.3), (42, 0.4, 0.4), (69, 0.6, 0.5))
                      for e, v in (("aleatorio", a), ("diversidade", d))]
        r = resumir(resultados)
        delta = r["delta_diversidade_menos_aleatorio"]
        self.assertAlmostEqual(delta["media"], 0)
        self.assertAlmostEqual(delta["desvio_padrao_amostral"], 0.1)
        self.assertIsNone(r["intervalo_confianca"])
        with self.assertRaises(ValueError):
            resumir(resultados[:-1])


if __name__ == "__main__":
    unittest.main()
