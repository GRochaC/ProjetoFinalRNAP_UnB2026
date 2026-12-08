import hashlib
import json
import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts.criar_notebook_colab import criar_notebook
from scripts.empacotar_colab import empacotar
from scripts.exportar_resultados import LEVE, exportar


class TestPacoteColab(unittest.TestCase):
    def test_pacote_tem_apenas_escopo_permitido_e_hashes_validos(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "pacote.zip"
            empacotar(saida)
            with zipfile.ZipFile(saida) as z:
                manifesto = json.loads(z.read("pacote_manifesto.json"))
                for nome, digest in manifesto["arquivos_sha256"].items():
                    self.assertEqual(hashlib.sha256(z.read(nome)).hexdigest(), digest)
                    self.assertNotIn("teste/", nome)
                    self.assertNotIn(".cache", nome)
                    self.assertNotIn(".aws", nome)
                    self.assertNotIn(".codex", nome)
                dados = [n for n in z.namelist() if n.endswith(".jsonl")]
                self.assertEqual(len(dados), 7)
                self.assertTrue(all("data/treinamento/preparado_v1/" in n for n in dados))
                self.assertIn("scripts/treinar_colab_seguro.py", z.namelist())
                self.assertIn("scripts/persistir_checkpoints.py", z.namelist())
                extraido = Path(pasta) / "extraido"
                z.extractall(extraido)
            ajuda = subprocess.run([sys.executable, "-m", "scripts.treinar_avaliador", "--help"],
                                   cwd=extraido, text=True, capture_output=True)
            self.assertEqual(ajuda.returncode, 0, ajuda.stderr)
            self.assertIn("--retomar", ajuda.stdout)
            with self.assertRaises(FileExistsError):
                empacotar(saida)

    def test_notebook_codigo_compila_e_nao_tem_saidas(self):
        with tempfile.TemporaryDirectory() as pasta:
            notebook = criar_notebook(Path(pasta) / "teste.ipynb")
            codigos = [c for c in notebook["cells"] if c["cell_type"] == "code"]
            self.assertEqual(len(codigos), 9)
            for i, celula in enumerate(codigos):
                self.assertEqual(celula["outputs"], [])
                compile("".join(celula["source"]), f"celula_{i}", "exec")
            texto = "\n".join("".join(c["source"]) for c in notebook["cells"])
            self.assertIn("25 GB livres", texto)
            self.assertIn("scripts.treinar_colab_seguro", texto)
            self.assertIn("RNAP_trabalho2/bertimbau_v2", texto)
            self.assertIn("rnap_colab_v2.zip", texto)

    def test_exporta_parcial_com_identidade_e_sem_otimizador(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta) / "resultados"
            execucao = raiz / "principal/semente_67/aleatorio"
            execucao.mkdir(parents=True)
            for nome in LEVE:
                (execucao / nome).write_text("{}")
            (execucao / "melhor.pt").write_bytes(b"checkpoint ficticio")
            (execucao / "ultimo.pt").write_bytes(b"otimizador nao exportado")
            resumo = {"modo": "principal", "semente_selecao": 67, "estrategia": "aleatorio",
                      "treino_servicos": 50, "validacao_servicos": 200,
                      "checkpoint_sha256": hashlib.sha256((execucao / "melhor.pt").read_bytes()).hexdigest()}
            (execucao / "concluida.json").write_text(json.dumps(resumo))
            (execucao / "salvamento.json").write_text('{"versao_salvamento": 2}')
            with self.assertRaisesRegex(ValueError, "ainda não confirmada"):
                exportar(raiz, Path(pasta) / "antes_publicacao.zip", parcial=True)
            (execucao / "publicacao.json").write_text(json.dumps({
                "versao_salvamento": 2,
                "arquivos_sha256": {n: hashlib.sha256((execucao / n).read_bytes()).hexdigest()
                                    for n in (*LEVE, "melhor.pt", "salvamento.json")},
            }))
            with self.assertRaisesRegex(ValueError, "faltam"):
                exportar(raiz, Path(pasta) / "incompleto.zip")
            leve, modelos = Path(pasta) / "leve.zip", Path(pasta) / "modelos.zip"
            manifesto = exportar(raiz, leve, parcial=True)
            self.assertEqual(len(manifesto["concluidas"]), 1)
            self.assertEqual(len(manifesto["faltantes"]), 5)
            with zipfile.ZipFile(leve) as z:
                self.assertFalse(any(n.endswith(".pt") for n in z.namelist()))
                self.assertIn("principal/semente_67/aleatorio/salvamento.json", z.namelist())
            exportar(raiz, modelos, modelos=True, parcial=True)
            with zipfile.ZipFile(modelos) as z:
                self.assertEqual([n for n in z.namelist() if n.endswith(".pt")],
                                 ["principal/semente_67/aleatorio/melhor.pt"])
            (execucao / "melhor.pt").write_bytes(b"alterado")
            with self.assertRaisesRegex(ValueError, "alterado"):
                exportar(raiz, Path(pasta) / "corrompido.zip", parcial=True)


if __name__ == "__main__":
    unittest.main()
