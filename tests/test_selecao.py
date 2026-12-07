import hashlib
import json
import tempfile
import unittest
from pathlib import Path

import numpy as np

from scripts.gerar_embeddings import PREFIXO, combinar_blocos, preparar_blocos
from scripts.selecionar_exemplos import executar, selecionar_diversidade


class TokenizerTeste:
    """Tokenizer mínimo para testar fronteiras sem baixar o modelo."""
    bos_token_id = 0
    eos_token_id = 2

    def __call__(self, texto, add_special_tokens=True, **kwargs):
        ids = [ord(c) + 10 for c in texto]
        if add_special_tokens:
            ids = [self.bos_token_id] + ids + [self.eos_token_id]
        return {"input_ids": ids}

    def num_special_tokens_to_add(self, pair=False):
        return 2


class TestBlocos(unittest.TestCase):
    def test_preserva_tokens_e_limites(self):
        tokenizer = TokenizerTeste()
        capacidade = 512 - len(PREFIXO) - 2
        # Título + separador + definição ocupam exatamente a capacidade, e depois um token a mais.
        registros = [
            {"id": 1, "nome_servico": "A", "o_que_e": "x" * (capacidade - 3)},
            {"id": 2, "nome_servico": "B", "o_que_e": "y" * (capacidade - 2)},
        ]
        blocos, donos, pesos, comprimentos = preparar_blocos(tokenizer, registros)
        self.assertEqual([r["quantidade_blocos"] for r in comprimentos], [1, 2])
        self.assertEqual(pesos, [capacidade, capacidade, 1])
        for indice, registro in enumerate(registros):
            reconstruido = []
            for bloco, dono in zip(blocos, donos):
                self.assertLessEqual(len(bloco["input_ids"]), 512)
                self.assertEqual(len(bloco["attention_mask"]), len(bloco["input_ids"]))
                if dono == indice:
                    reconstruido.extend(bloco["input_ids"][1 + len(PREFIXO):-1])
            esperado = tokenizer(registro["nome_servico"] + "\n\n" + registro["o_que_e"],
                                 add_special_tokens=False)["input_ids"]
            self.assertEqual(reconstruido, esperado)

    def test_media_ponderada_e_normalizacao(self):
        vetores = np.array([[1., 0.], [0., 1.], [-1., 0.]])
        resultado = combinar_blocos(vetores, [0, 0, 1], [3, 1, 5], 2)
        np.testing.assert_allclose(resultado[0], np.array([3., 1.]) / np.sqrt(10), atol=1e-7)
        np.testing.assert_allclose(resultado[1], [-1, 0])
        np.testing.assert_allclose(np.linalg.norm(resultado, axis=1), 1, atol=1e-7)

    def test_rejeita_candidato_sem_bloco(self):
        with self.assertRaises(ValueError):
            combinar_blocos(np.array([[1., 0.]]), [0], [1], 2)


class TestSelecao(unittest.TestCase):
    def setUp(self):
        self.vetores = np.array([[1, 0], [.98, .2], [-1, 0], [-.98, .2], [0, -1], [.2, -.98]], dtype=np.float32)
        self.vetores /= np.linalg.norm(self.vetores, axis=1, keepdims=True)

    def test_representantes_distintos_e_reprodutiveis(self):
        for semente in (67, 42, 69):
            escolhidos, grupos, distancias = selecionar_diversidade(self.vetores, 3, semente)
            repetidos, grupos_repetidos, _ = selecionar_diversidade(self.vetores, 3, semente)
            self.assertEqual(escolhidos, repetidos)
            np.testing.assert_array_equal(grupos, grupos_repetidos)
            self.assertEqual(len(set(escolhidos)), 3)
            for grupo, (escolhido, distancia) in enumerate(zip(escolhidos, distancias)):
                self.assertEqual(grupos[escolhido], grupo)
                membros = np.flatnonzero(grupos == grupo)
                centro = self.vetores[membros].mean(axis=0)
                quadrados = ((self.vetores[membros] - centro) ** 2).sum(axis=1)
                self.assertAlmostEqual(distancia, float(quadrados.min()), places=6)

    def test_fluxo_completo_e_hash_de_origem(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            entrada = raiz / "candidatos.jsonl"
            registros = [{"id": i, "nome_servico": f"Serviço {i}", "o_que_e": f"Definição {i}"}
                         for i in range(1, 7)]
            entrada.write_text("".join(json.dumps(r) + "\n" for r in reversed(registros)))
            embeddings = raiz / "embeddings"
            embeddings.mkdir()
            np.save(embeddings / "embeddings.npy", self.vetores)
            (embeddings / "ids.json").write_text(json.dumps(list(range(1, 7))))
            meta = {
                "embeddings_gerados": True, "dimensoes": 2,
                "sha256_entrada": hashlib.sha256(entrada.read_bytes()).hexdigest(),
                "sha256_embeddings": hashlib.sha256((embeddings / "embeddings.npy").read_bytes()).hexdigest(),
            }
            (embeddings / "metadados.json").write_text(json.dumps(meta))
            saida = raiz / "selecoes"
            resultado = executar(entrada, embeddings, saida, quantidade=3)
            uniao = set()
            for repeticao in resultado["repeticoes"]:
                for estrategia in ("aleatorio", "diversidade"):
                    selecionados = repeticao[f"ids_{estrategia}"]
                    self.assertEqual(len(set(selecionados)), 3)
                    self.assertTrue(set(selecionados) <= set(range(1, 7)))
                    uniao.update(selecionados)
            fichas = [json.loads(linha) for linha in (saida / "uniao_para_anotar.jsonl").read_text().splitlines()]
            self.assertEqual({r["id"] for r in fichas}, uniao)
            self.assertEqual(len(fichas), len(uniao))
            self.assertTrue(all(set(r) == {"id", "titulo", "definicao"} for r in fichas))
            with self.assertRaises(FileExistsError):
                executar(entrada, embeddings, saida, quantidade=3)
            (embeddings / "ids.json").write_text(json.dumps(list(reversed(range(1, 7)))))
            with self.assertRaises(ValueError):
                executar(entrada, embeddings, raiz / "invalido", quantidade=3)
            self.assertFalse((raiz / "invalido").exists())


if __name__ == "__main__":
    unittest.main()
