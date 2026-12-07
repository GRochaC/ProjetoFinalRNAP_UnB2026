import json
import tempfile
import unittest
from pathlib import Path

from scripts.preparar_piloto import preparar_piloto


class PilotoTests(unittest.TestCase):
    def test_sorteio_reproduzivel_preserva_texto_e_protege_anotacoes(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            entrada = raiz / "candidatos.jsonl"
            registros = [
                {"id": i, "nome_servico": f"Serviço {i}", "o_que_e": "Primeiro.\n\nSegundo.",
                 "url": f"https://exemplo/{i}", "data_coleta": "2026-12-06"}
                for i in range(30)
            ]
            original = "".join(json.dumps(r) + "\n" for r in registros)
            entrada.write_text(original, encoding="utf-8")
            amostra = preparar_piloto(entrada, raiz / "piloto", quantidade=20)
            self.assertEqual(entrada.read_text(encoding="utf-8"), original)
            self.assertEqual(len({r["id"] for r in amostra}), 20)
            self.assertTrue(all(r in registros for r in amostra))
            fichas = [json.loads(l) for l in (raiz / "piloto/anotacoes.jsonl").read_text().splitlines()]
            for registro, ficha in zip(amostra, fichas):
                self.assertEqual(ficha["definicao"], registro["o_que_e"])
                self.assertEqual(ficha["id_exemplo"], registro["id"])
                self.assertTrue(all(v is None for v in ficha["rotulos"].values()))
                self.assertIsNone(ficha["tempo_segundos"])
            arquivo = raiz / "piloto/anotacoes.jsonl"
            arquivo.write_text("anotação em andamento", encoding="utf-8")
            with self.assertRaises(FileExistsError):
                preparar_piloto(entrada, raiz / "piloto", quantidade=20)
            self.assertEqual(arquivo.read_text(), "anotação em andamento")
            entrada.write_text("".join(json.dumps(r) + "\n" for r in reversed(registros)))
            self.assertEqual(amostra, preparar_piloto(entrada, raiz / "repeticao", quantidade=20))

    def test_quantidade_invalida_nao_cria_saida(self):
        with tempfile.TemporaryDirectory() as pasta:
            entrada, saida = Path(pasta) / "entrada", Path(pasta) / "saida"
            entrada.write_text("", encoding="utf-8")
            with self.assertRaises(ValueError):
                preparar_piloto(entrada, saida)
            self.assertFalse(saida.exists())


if __name__ == "__main__":
    unittest.main()
