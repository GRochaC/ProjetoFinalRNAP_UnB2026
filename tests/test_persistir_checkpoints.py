import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from scripts.persistir_checkpoints import EPOCA, FINAIS, Persistencia, copiar_verificado, sha256


def preparar_local(pasta):
    pasta.mkdir(parents=True)
    for nome in EPOCA:
        (pasta / nome).write_text("original")
    (pasta / "execucao.json").write_text("{}")


class TestPersistencia(unittest.TestCase):
    def test_copia_interrompida_preserva_snapshot_anterior(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            trabalho, remoto = raiz / "local", raiz / "drive"
            preparar_local(trabalho)
            persistencia = Persistencia(trabalho, remoto, tentativas=1, espera=0)
            primeiro = persistencia.salvar_epoca(1)
            (trabalho / "ultimo.pt").write_text("época dois")

            def falhar(origem, destino):
                if origem.name == "ultimo.pt":
                    destino.write_text("parcial")
                    raise OSError("Drive desconectado")
                return copiar_verificado(origem, destino)

            with patch("scripts.persistir_checkpoints.copiar_verificado", side_effect=falhar):
                with self.assertRaisesRegex(OSError, "preservados"):
                    persistencia.salvar_epoca(2)
            self.assertTrue((primeiro / "snapshot.json").exists())
            restaurada = raiz / "nova_sessao"
            Persistencia(restaurada, remoto).restaurar()
            self.assertEqual((restaurada / "ultimo.pt").read_text(), "original")

    def test_snapshot_corrompido_recua_e_nao_reinicia_se_todos_invalidos(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            trabalho, remoto = raiz / "local", raiz / "drive"
            preparar_local(trabalho)
            p = Persistencia(trabalho, remoto)
            antigo = p.salvar_epoca(1)
            (trabalho / "ultimo.pt").write_text("época dois")
            novo = p.salvar_epoca(2)
            (novo / "ultimo.pt").write_text("corrompido")
            restaurada = raiz / "nova_sessao"
            Persistencia(restaurada, remoto).restaurar()
            self.assertEqual((restaurada / "ultimo.pt").read_text(), "original")
            (antigo / "ultimo.pt").write_text("também corrompido")
            with self.assertRaisesRegex(ValueError, "nenhum íntegro"):
                Persistencia(raiz / "outra_sessao", remoto).restaurar()

    def test_retencao_e_publicacao_final_antes_da_limpeza(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            trabalho, remoto = raiz / "local", raiz / "drive"
            preparar_local(trabalho)
            p = Persistencia(trabalho, remoto)
            for epoca in (1, 2, 3):
                (trabalho / "ultimo.pt").write_text(str(epoca))
                p.salvar_epoca(epoca)
            self.assertEqual(len(list(p.snapshots.iterdir())), 2)
            for nome in FINAIS:
                if not (trabalho / nome).exists():
                    (trabalho / nome).write_text("{}")
            (trabalho / "concluida.json").write_text(json.dumps(
                {"checkpoint_sha256": sha256(trabalho / "melhor.pt")}))
            p.publicar()
            self.assertEqual(len(list(p.snapshots.iterdir())), 1)
            self.assertTrue((remoto / "publicacao.json").exists())
            self.assertTrue((remoto / "salvamento.json").exists())
            nova = raiz / "nova_sessao"
            self.assertEqual(Persistencia(nova, remoto).restaurar(), "final")
            self.assertEqual((nova / "concluida.json").read_bytes(), (trabalho / "concluida.json").read_bytes())

    def test_publicacao_com_falha_nao_marca_conclusao(self):
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            trabalho, remoto = raiz / "local", raiz / "drive"
            preparar_local(trabalho)
            for nome in FINAIS:
                if not (trabalho / nome).exists():
                    (trabalho / nome).write_text("{}")
            (trabalho / "concluida.json").write_text(json.dumps(
                {"checkpoint_sha256": sha256(trabalho / "melhor.pt")}))
            p = Persistencia(trabalho, remoto, tentativas=1, espera=0)
            with patch("scripts.persistir_checkpoints.copiar_verificado", side_effect=OSError("sem espaço")):
                with self.assertRaises(OSError):
                    p.publicar()
            self.assertFalse((remoto / "concluida.json").exists())
            self.assertFalse((remoto / "publicacao.json").exists())
            self.assertTrue((trabalho / "melhor.pt").exists())


class TestTreinoSeguro(unittest.TestCase):
    def test_fluxo_preserva_resultado_numerico_e_restaura_concluido_sem_treinar(self):
        import torch
        from transformers import BertConfig, BertModel
        from scripts.config import RAIZ_PROJETO
        from scripts.treinar_avaliador import executar
        from scripts.treinar_colab_seguro import executar_seguro

        class Tokenizer:
            cls_token_id, sep_token_id, pad_token_id = 1, 2, 0

            def num_special_tokens_to_add(self, pair=False):
                return 2

            def __call__(self, texto, **kwargs):
                return {"input_ids": [3 + sum(map(ord, p)) % 59 for p in texto.split()]}

        def fabrica(config, cache):
            config = BertConfig(vocab_size=64, hidden_size=8, num_hidden_layers=1,
                                num_attention_heads=2, intermediate_size=16)
            config._attn_implementation = "eager"
            return Tokenizer(), BertModel(config, add_pooling_layer=False)

        torch.set_num_threads(1)
        with tempfile.TemporaryDirectory() as pasta:
            raiz = Path(pasta)
            projeto = raiz / "projeto"
            for nome in ("configs/treinamento_colab_v1.json", "configs/bertimbau_base_v1.json",
                         "scripts/treinar_avaliador.py", "scripts/auditar_tokenizacao.py"):
                destino = projeto / nome
                destino.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(RAIZ_PROJETO / nome, destino)
            shutil.copytree(RAIZ_PROJETO / "data/treinamento/preparado_v1", projeto / "data/treinamento/preparado_v1")
            config_path = projeto / "configs/treinamento_colab_v1.json"
            config = json.loads(config_path.read_text())
            config["ensaio"] = {"epocas": 2, "treino_servicos": 8, "validacao_servicos": 8}
            config_path.write_text(json.dumps(config))
            executar(projeto, raiz / "baseline", 67, "aleatorio", modo="ensaio", dispositivo="cpu", fabrica=fabrica)
            executar_seguro(projeto, raiz / "drive", raiz / "local", 67, "aleatorio",
                            dispositivo="cpu", fabrica=fabrica, minimo_local_bytes=0)
            relativo = "ensaio/semente_67/aleatorio/"
            self.assertEqual((raiz / "baseline" / relativo / "previsoes_validacao.jsonl").read_bytes(),
                             (raiz / "drive" / relativo / "previsoes_validacao.jsonl").read_bytes())
            self.assertFalse((raiz / "drive" / relativo / "ultimo.pt").exists())
            salvar_real = Persistencia.salvar_epoca

            def interromper_apos_commit(instancia, epoca):
                salvar_real(instancia, epoca)
                raise OSError("sessão perdida após snapshot confirmado")

            with patch.object(Persistencia, "salvar_epoca", interromper_apos_commit):
                with self.assertRaisesRegex(OSError, "sessão perdida"):
                    executar_seguro(projeto, raiz / "drive_interrompido", raiz / "local_perdido", 67, "aleatorio",
                                    dispositivo="cpu", fabrica=fabrica, minimo_local_bytes=0)
            shutil.rmtree(raiz / "local_perdido")
            executar_seguro(projeto, raiz / "drive_interrompido", raiz / "sessao_restaurada", 67, "aleatorio",
                            dispositivo="cpu", fabrica=fabrica, minimo_local_bytes=0)
            self.assertEqual((raiz / "baseline" / relativo / "previsoes_validacao.jsonl").read_bytes(),
                             (raiz / "drive_interrompido" / relativo / "previsoes_validacao.jsonl").read_bytes())
            with patch("scripts.treinar_avaliador.carregar_componentes", side_effect=AssertionError("não deve treinar")):
                resultado = executar_seguro(projeto, raiz / "drive", raiz / "nova_sessao", 67, "aleatorio",
                                            dispositivo="cpu", fabrica=lambda *args: self.fail("treino repetido"), minimo_local_bytes=0)
            self.assertEqual(resultado["epocas_executadas"], 2)


if __name__ == "__main__":
    unittest.main()
