import json
import shutil
import tempfile
import unittest
from pathlib import Path

from scripts.config import RAIZ_PROJETO
from scripts.preparar_treinamento import CRITERIOS, converter, ler, preparar


class TestPrepararTreinamento(unittest.TestCase):
    def test_dados_reais_mapeamento_reproducao_e_protecao(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "primeira"
            manifesto = preparar(saida=saida)
            repeticao = preparar(saida=Path(pasta) / "segunda")
            self.assertEqual(manifesto, repeticao)
            self.assertEqual(len(manifesto["execucoes"]), 6)
            self.assertEqual(manifesto["arquivos"]["validacao.jsonl"]["quantidade"], 200)
            fichas = {r["id_exemplo"]: r for r in ler(
                RAIZ_PROJETO / "data/anotacoes/treinamento/anotacoes.jsonl"
            )}
            for execucao in manifesto["execucoes"]:
                registros = ler(saida / execucao["arquivo_treino"])
                self.assertEqual(len(registros), 50)
                for registro in registros:
                    original = fichas[registro["id_exemplo"]]
                    self.assertEqual(set(registro), {"id_exemplo", "texto", "labels"})
                    self.assertEqual(registro["texto"], original["titulo"] + "\n\n" + original["definicao"])
                    self.assertEqual(registro["labels"], [original["rotulos"][c] for c in CRITERIOS])
            with self.assertRaises(FileExistsError):
                preparar(saida=saida)

    def test_rejeita_rotulo_ausente_e_duvida_impeditiva(self):
        ficha = ler(RAIZ_PROJETO / "data/anotacoes/treinamento/anotacoes.jsonl")[0]
        ficha["rotulos"][CRITERIOS[0]] = None
        with self.assertRaises(ValueError):
            converter(ficha)
        ficha["rotulos"][CRITERIOS[0]] = 0
        ficha["duvidas"] = [{"impede_conclusao": True, "decisao": None}]
        with self.assertRaises(ValueError):
            converter(ficha)

    def test_rejeita_vazamento_antes_de_gravar(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            fontes = ["data/anotacoes/treinamento/anotacoes.jsonl",
                      "data/anotacoes/validacao/anotacoes.jsonl",
                      "data/particoes/validacao.jsonl", "data/particoes/teste.jsonl"]
            for relativo in fontes:
                destino = raiz / relativo
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(RAIZ_PROJETO / relativo, destino)
            teste = raiz / "data/particoes/teste.jsonl"
            registros = ler(teste)
            registros[0]["id"] = ler(raiz / fontes[0])[0]["id_exemplo"]
            teste.write_text("".join(json.dumps(r) + "\n" for r in registros))
            saida = raiz / "saida"
            with self.assertRaisesRegex(ValueError, "Sobreposição"):
                preparar(raiz, saida)
            self.assertFalse(saida.exists())


if __name__ == "__main__":
    unittest.main()
