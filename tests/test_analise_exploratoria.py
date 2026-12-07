import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from scripts.analise_exploratoria import analisar_servicos


class AnaliseTests(unittest.TestCase):
    def test_deduplicacao_global_e_estatisticas_por_orgao(self):
        registros = [
            {"id": 1, "nome_servico": "A", "o_que_e": "abc", "orgao": "Órgão A", "url": "https://exemplo/1"},
            {"id": 2, "nome_servico": " A ", "o_que_e": "abc\n", "orgao": "Órgão B", "url": "https://exemplo/2"},
            {"id": 3, "nome_servico": "AB", "o_que_e": "abcd", "orgao": "Órgão A", "url": "https://exemplo/3"},
            {"id": 4, "nome_servico": "ABC", "o_que_e": "abcde", "orgao": "Órgão B", "url": "https://exemplo/4"},
            {"id": 5, "nome_servico": "Outro", "o_que_e": "alterado", "orgao": "Órgão B", "url": "https://exemplo/1#topo"},
        ]
        with tempfile.TemporaryDirectory() as pasta:
            entrada, saida, limpo = [Path(pasta) / nome for nome in ("servicos.jsonl", "analise.jsonl", "limpo.jsonl")]
            original = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in registros)
            entrada.write_text(original, encoding="utf-8")
            terminal = io.StringIO()
            with redirect_stdout(terminal):
                analise = analisar_servicos(entrada, saida, limpo)
            self.assertEqual(entrada.read_text(), original)
            self.assertEqual([json.loads(l)["id"] for l in limpo.read_text().splitlines()], [1, 3, 4])
            self.assertEqual(analise, [json.loads(l) for l in saida.read_text().splitlines()])
            self.assertEqual(analise[0]["quantidade_servicos"], 2)
            self.assertEqual(analise[0]["tamanho_medio_texto_caracteres"], 7)
            self.assertEqual(analise[0]["desvio_padrao_texto_caracteres"], 1)
            self.assertAlmostEqual(analise[0]["proporcao"], 2 / 3)
            self.assertEqual(analise[1]["tamanho_medio_texto_caracteres"], 10)
            self.assertEqual(analise[1]["desvio_padrao_texto_caracteres"], 0)
            self.assertAlmostEqual(sum(r["proporcao"] for r in analise), 1)
            self.assertIn("id=2", terminal.getvalue())
            self.assertIn("id=5", terminal.getvalue())

    def test_corpus_vazio(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada, saida, limpo = [Path(pasta) / nome for nome in ("entrada", "saida", "limpo")]
            entrada.touch()
            with redirect_stdout(io.StringIO()):
                self.assertEqual(analisar_servicos(entrada, saida, limpo), [])
            self.assertEqual(saida.read_text(), "")

    def test_json_invalido_preserva_saida_anterior(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada, saida, limpo = [Path(pasta) / nome for nome in ("entrada", "saida", "limpo")]
            entrada.write_text('{"incompleto":', encoding="utf-8")
            saida.write_text("anterior", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "linha 1"):
                analisar_servicos(entrada, saida, limpo)
            self.assertEqual(saida.read_text(), "anterior")

    def test_impede_sobrescrever_entrada(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada = Path(pasta) / "entrada"
            with self.assertRaisesRegex(ValueError, "distintos"):
                analisar_servicos(entrada, entrada, Path(pasta) / "limpo")


if __name__ == "__main__":
    unittest.main()
