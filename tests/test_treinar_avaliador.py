import copy
import json
import shutil
import tempfile
import unittest
from functools import partial
from pathlib import Path
from unittest.mock import patch

import torch
from torch.utils.data import DataLoader
from transformers import BertConfig, BertModel

from scripts.config import RAIZ_PROJETO
from scripts.treinar_avaliador import (
    Avaliador, carregar_componentes, escolher_limiares, executar, fixar_semente, ler_json,
    metricas, montar_lote, tokenizar, treinar_epoca,
)


class TokenizerTeste:
    cls_token_id = 1
    sep_token_id = 2
    pad_token_id = 0

    def num_special_tokens_to_add(self, pair=False):
        return 2

    def __call__(self, texto, **kwargs):
        return {"input_ids": [3 + sum(map(ord, palavra)) % 59 for palavra in texto.split()]}


def fabrica_teste(config, cache):
    config = BertConfig(vocab_size=64, hidden_size=8, num_hidden_layers=1,
                        num_attention_heads=2, intermediate_size=16,
                        hidden_dropout_prob=0.1, attention_probs_dropout_prob=0.1)
    config._attn_implementation = "eager"
    return TokenizerTeste(), BertModel(config, add_pooling_layer=False)


class TestTreinamento(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        torch.set_num_threads(1)

    def test_metricas_e_limiares_sem_vazamento_ou_ajuste_em_classe_unica(self):
        labels = [[1, 0, 0], [0, 1, 0]]
        probs = [[0.8, 0.1, 0.1], [0.7, 0.9, 0.1]]
        resultado = metricas(labels, probs, [0.5] * 3)
        self.assertAlmostEqual(resultado["macro_f1"], (2 / 3 + 1) / 3)
        escolhidos = escolher_limiares(labels, probs, [0.5, 0.75, 0.85])
        self.assertEqual(escolhidos, [0.75, 0.5, 0.5])

    def test_carrega_encoder_por_from_pretrained_sem_rede(self):
        with tempfile.TemporaryDirectory() as pasta:
            tokenizer, encoder = fabrica_teste({}, None)
            encoder.save_pretrained(pasta)
            with patch("scripts.treinar_avaliador.AutoTokenizer.from_pretrained", return_value=tokenizer):
                _, carregado = carregar_componentes({"modelo": pasta, "revisao": "local"}, Path(pasta) / "cache")
            for p, q in zip(encoder.parameters(), carregado.parameters()):
                torch.testing.assert_close(p, q, rtol=0, atol=0)

    def test_blocos_recebem_uma_previsao_e_gradientes_por_servico(self):
        fixar_semente(42)
        tokenizer, encoder = fabrica_teste({}, None)
        modelo = Avaliador(encoder, dropout=0)
        dados = tokenizar([
            {"id_exemplo": 1, "texto": "palavra " * 511, "labels": [1, 0, 1]},
            {"id_exemplo": 2, "texto": "texto curto", "labels": [0, 1, 0]},
        ], tokenizer, 512)
        entradas, labels, _ = montar_lote(dados, tokenizer.pad_token_id)
        self.assertEqual(entradas["donos"].tolist(), [0, 0, 1])
        logits = modelo(**entradas)
        self.assertEqual(tuple(logits.shape), (2, 3))
        torch.nn.functional.binary_cross_entropy_with_logits(logits, labels).backward()
        self.assertGreater(encoder.embeddings.word_embeddings.weight.grad.abs().sum().item(), 0)
        self.assertGreater(modelo.classificador.weight.grad.abs().sum().item(), 0)

    def test_acumulacao_equivale_a_lote_maior_incluindo_ultima_janela(self):
        fixar_semente(42)
        tokenizer, encoder = fabrica_teste({}, None)
        encoder.config.hidden_dropout_prob = 0
        for modulo in encoder.modules():
            if isinstance(modulo, torch.nn.Dropout):
                modulo.p = 0
        pequeno = Avaliador(encoder, dropout=0)
        grande = copy.deepcopy(pequeno)
        dados = tokenizar([{"id_exemplo": i, "texto": f"serviço exemplo {i}",
                            "labels": [i % 2, 0, 1]} for i in range(5)], tokenizer, 512)
        for modelo, batch, acumulacao in ((pequeno, 2, 2), (grande, 4, 1)):
            optimizer = torch.optim.SGD(modelo.parameters(), lr=0.01)
            scheduler = torch.optim.lr_scheduler.LambdaLR(optimizer, lambda _: 1)
            loader = DataLoader(dados, batch_size=batch, collate_fn=partial(montar_lote, pad_id=0))
            _, passos = treinar_epoca(modelo, loader, optimizer, scheduler, "cpu", acumulacao, 100)
            self.assertEqual(passos, 2)
        for p, q in zip(pequeno.parameters(), grande.parameters()):
            torch.testing.assert_close(p, q, rtol=1e-5, atol=1e-7)

    def test_fluxo_retoma_identico_apos_interrupcao(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta) / "projeto"
            for relativo in (
                "configs/treinamento_colab_v1.json", "configs/bertimbau_base_v1.json",
                "scripts/treinar_avaliador.py", "scripts/auditar_tokenizacao.py",
            ):
                destino = raiz / relativo
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(RAIZ_PROJETO / relativo, destino)
            shutil.copytree(RAIZ_PROJETO / "data/treinamento/preparado_v1", raiz / "data/treinamento/preparado_v1")
            config_path = raiz / "configs/treinamento_colab_v1.json"
            config = ler_json(config_path)
            config["ensaio"] = {"epocas": 2, "treino_servicos": 8, "validacao_servicos": 8}
            config_path.write_text(json.dumps(config))
            completos, interrompidos = Path(pasta) / "completo", Path(pasta) / "interrompido"
            argumentos = dict(raiz=raiz, semente=67, estrategia="aleatorio", modo="ensaio",
                              dispositivo="cpu", fabrica=fabrica_teste)
            executar(saida=completos, **argumentos)
            chamadas = 0

            def interromper(*args, **kwargs):
                nonlocal chamadas
                chamadas += 1
                if chamadas == 2:
                    raise RuntimeError("interrupção simulada")
                return treinar_epoca(*args, **kwargs)

            with patch("scripts.treinar_avaliador.treinar_epoca", side_effect=interromper):
                with self.assertRaisesRegex(RuntimeError, "simulada"):
                    executar(saida=interrompidos, **argumentos)
            executar(saida=interrompidos, retomar=True, **argumentos)
            relativo = "ensaio/semente_67/aleatorio"
            estado_a = torch.load(completos / relativo / "ultimo.pt", weights_only=False)
            estado_b = torch.load(interrompidos / relativo / "ultimo.pt", weights_only=False)
            for nome, tensor in estado_a["modelo"].items():
                torch.testing.assert_close(tensor, estado_b["modelo"][nome], rtol=0, atol=0)
            self.assertEqual((completos / relativo / "previsoes_validacao.jsonl").read_bytes(),
                             (interrompidos / relativo / "previsoes_validacao.jsonl").read_bytes())
            # O ensaio efetivamente atualizou pesos, inclusive do encoder.
            fixar_semente(67)
            _, inicial = fabrica_teste({}, None)
            self.assertFalse(torch.equal(inicial.embeddings.word_embeddings.weight,
                            estado_a["modelo"]["encoder.embeddings.word_embeddings.weight"]))
            repetido = executar(saida=interrompidos, retomar=True, **argumentos)
            self.assertEqual(repetido["epocas_executadas"], 2)
            with self.assertRaises(FileExistsError):
                executar(saida=interrompidos, **argumentos)
            config["taxa_aprendizado"] = 0.001
            config_path.write_text(json.dumps(config))
            with self.assertRaisesRegex(ValueError, "mudaram"):
                executar(saida=interrompidos, retomar=True, **argumentos)


if __name__ == "__main__":
    unittest.main()
