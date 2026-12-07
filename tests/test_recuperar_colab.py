import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.recuperar_execucao_colab import ARQUIVOS_FINAIS, digest, recuperar


class TestRecuperacao(unittest.TestCase):
    def preparar(self, raiz):
        drive = raiz / "drive"
        origem = drive / "principal/semente_69/diversidade"
        origem.mkdir(parents=True)
        for nome in ARQUIVOS_FINAIS:
            (origem / nome).write_text("original")
        (origem / "execucao.json").write_text(json.dumps(
            {"modo": "principal", "semente_selecao": 69, "estrategia": "diversidade"}))
        (origem / "ultimo.pt").write_bytes(b"checkpoint original")
        return drive, origem

    def test_copia_somente_final_apos_sucesso_e_preserva_checkpoint_original(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            drive, origem = self.preparar(raiz)
            local = raiz / "local"
            trabalho = local / "principal/semente_69/diversidade"

            def simular_treino(comando, **kwargs):
                self.assertEqual(comando[comando.index("--saida") + 1], str(local))
                self.assertEqual((trabalho / "ultimo.pt").read_bytes(), b"checkpoint original")
                self.assertFalse((origem / "concluida.json").exists())
                (trabalho / "melhor.pt").write_bytes(b"modelo concluido")
                (trabalho / "concluida.json").write_text(json.dumps(
                    {"checkpoint_sha256": digest(trabalho / "melhor.pt")}))

            with patch("scripts.recuperar_execucao_colab.subprocess.run", side_effect=simular_treino):
                recuperar(raiz, drive, local)
            self.assertEqual((origem / "ultimo.pt").read_bytes(), b"checkpoint original")
            self.assertEqual((origem / "melhor.pt").read_bytes(), b"modelo concluido")
            self.assertEqual((origem / "concluida.json").read_bytes(), (trabalho / "concluida.json").read_bytes())

    def test_falha_de_treino_nao_altera_arquivos_no_drive(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            drive, origem = self.preparar(raiz)
            antes = {p.name: p.read_bytes() for p in origem.iterdir()}
            with patch("scripts.recuperar_execucao_colab.subprocess.run",
                       side_effect=subprocess.CalledProcessError(1, "teste")):
                with self.assertRaises(subprocess.CalledProcessError):
                    recuperar(raiz, drive, raiz / "local")
            self.assertEqual(antes, {p.name: p.read_bytes() for p in origem.iterdir()})


if __name__ == "__main__":
    unittest.main()
