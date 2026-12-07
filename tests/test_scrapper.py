import json
import io
import runpy
import sys
import tempfile
import threading
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch
from urllib.error import URLError
from urllib.parse import parse_qs, urlsplit

from scripts import scrapper


BASE = "https://www.gov.br"
LISTA = f"{BASE}/pt-br/orgaos"
ORGAOS = [f"{LISTA}/{nome}" for nome in ("a", "b", "c")]
SERVICO = """<div class="visao-servico">
<div class="header"><div class="titulo">Nome\ndo\t serviço
<span class="nomes-populares">Apelido</span></div></div>
<div class="servico-content"><div class="col-servico"><ul class="servico">
<li><a>O que é?</a><p>Primeiro\n parágrafo.</p><p>Segundo parágrafo.</p></li>
</ul></div></div></div>"""


def setUpModule():
    pasta = tempfile.TemporaryDirectory()
    config_log = patch.object(scrapper.config, "SAIDA_LOG", Path(pasta.name) / "testes.log")
    config_log.start()
    unittest.addModuleCleanup(pasta.cleanup)
    unittest.addModuleCleanup(config_log.stop)


def lista_orgaos(*urls):
    itens = "".join(
        f'<li class="item"><div class="titulo"><a href="{url}">'
        '<span class="contenttype-orgao state-published url">Órgão</span>'
        '</a></div></li>' for url in urls
    )
    return f'<div id="content-core"><form id="filtro_busca_orgaos"><ul class="listagem">{itens}</ul></form></div>'


def lista_servicos(*urls):
    itens = "".join(
        f'<li class="item"><div class="titulo"><a href="{url}">Serviço</a></div></li>'
        for url in urls
    )
    return f'<div id="content-core"><section class="servicos"><ul class="listagem">{itens}</ul></section></div>'


def pagina_falsa(url, intervalo):
    partes = urlsplit(url)
    inicio = int(parse_qs(partes.query).get("b_start:int", [0])[0])
    if partes.path == "/pt-br/orgaos":
        return {
            0: lista_orgaos(*ORGAOS[:2]),
            30: lista_orgaos(*ORGAOS[1:]),
            60: lista_orgaos(),
        }[inicio]
    if partes.path.startswith("/pt-br/orgaos/"):
        slug = partes.path.split("/")[-1]
        return lista_servicos(f"/pt-br/servicos/{slug}") if inicio == 0 else lista_servicos()
    return SERVICO


class ColetaTests(unittest.TestCase):
    def test_paginacao_em_dois_niveis_sem_duplicar_orgaos(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper, "baixar_html", side_effect=pagina_falsa
        ) as baixar:
            saida = Path(pasta) / "servicos.jsonl"
            self.assertEqual(scrapper.coletar_orgaos(LISTA, saida, intervalo=0), (3, 3, 0))
            registros = [json.loads(linha) for linha in saida.read_text().splitlines()]
            self.assertEqual(len(registros), 3)
            self.assertEqual([p.name for p in Path(pasta).iterdir()], ["servicos.jsonl"])
            for id_servico, (slug, registro) in enumerate(zip(("a", "b", "c"), registros), 1):
                data_coleta = datetime.fromisoformat(registro.pop("data_coleta"))
                self.assertEqual(data_coleta.utcoffset(), timedelta(hours=-3))
                self.assertLess(abs((datetime.now(data_coleta.tzinfo) - data_coleta).total_seconds()), 5)
                self.assertEqual(registro, {
                    "id": id_servico,
                    "orgao": slug,
                    "url_orgao": f"{LISTA}/{slug}",
                    "nome_servico": "Nome do serviço",
                    "o_que_e": "Primeiro parágrafo.\n\nSegundo parágrafo.",
                    "url": f"{BASE}/pt-br/servicos/{slug}",
                })
            self.assertEqual(baixar.call_count, 12)

    def test_limite_nao_visita_outros_orgaos(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper, "baixar_html", side_effect=pagina_falsa
        ) as baixar:
            self.assertEqual(
                scrapper.coletar_orgaos(LISTA, Path(pasta) / "servicos.jsonl", max_orgaos=1, intervalo=0),
                (1, 1, 0),
            )
            self.assertEqual(baixar.call_count, 4)
            self.assertEqual([p.name for p in Path(pasta).iterdir()], ["servicos.jsonl"])

    def test_falha_em_orgao_nao_impede_os_demais(self):
        def baixar(url, intervalo):
            if urlsplit(url).path == "/pt-br/orgaos/a":
                raise URLError("indisponível")
            return pagina_falsa(url, intervalo)

        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper, "baixar_html", side_effect=baixar
        ):
            saida = Path(pasta) / "servicos.jsonl"
            self.assertEqual(scrapper.coletar_orgaos(LISTA, saida, intervalo=0), (3, 2, 1))
            registros = [json.loads(linha) for linha in saida.read_text().splitlines()]
            self.assertEqual([r["orgao"] for r in registros], ["b", "c"])
            self.assertEqual([r["id"] for r in registros], [1, 2])

    def test_lista_repetida_encerra_coleta(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper, "baixar_html", return_value=lista_orgaos(*ORGAOS[:1])
        ) as baixar, patch.object(scrapper, "_coletar_orgao", return_value=(0, 0)) as coletar:
            self.assertEqual(scrapper.coletar_orgaos(LISTA, Path(pasta) / "servicos.jsonl", intervalo=0), (1, 0, 0))
            self.assertEqual(baixar.call_count, 2)
            coletar.assert_called_once()

    def test_links_relativos_fragmentos_e_duplicatas(self):
        html = lista_orgaos("/pt-br/orgaos/a#topo", ORGAOS[0], "javascript:void(0)")
        self.assertEqual(scrapper.extrair_links_orgaos(html, LISTA), ORGAOS[:1])

    def test_erro_de_html_nao_e_tratado_como_fim_da_lista(self):
        with self.assertRaises(ValueError):
            scrapper.extrair_links_orgaos("<html>Erro</html>", LISTA)

    def test_orgao_sem_servicos_remove_jsonl_vazio(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper, "baixar_html", return_value=lista_servicos()
        ):
            saida = Path(pasta) / "vazio.jsonl"
            self.assertEqual(scrapper.coletar_orgao(ORGAOS[0], saida, intervalo=0), (0, 0))
            self.assertFalse(saida.exists())

    def test_falha_na_listagem_remove_apenas_arquivo_vazio(self):
        for respostas, preservado in (
            ([URLError("indisponível")], False),
            ([lista_servicos("/pt-br/servicos/a"), SERVICO, URLError("indisponível")], True),
        ):
            with self.subTest(preservado=preservado), tempfile.TemporaryDirectory() as pasta, patch.object(
                scrapper, "baixar_html", side_effect=respostas
            ):
                saida = Path(pasta) / "orgao.jsonl"
                with self.assertRaises(URLError):
                    scrapper.coletar_orgao(ORGAOS[0], saida, intervalo=0)
                self.assertEqual(saida.exists(), preservado)
                if preservado:
                    self.assertTrue(json.loads(saida.read_text())["data_coleta"])

    def test_falha_em_todos_servicos_remove_jsonl_vazio(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper, "baixar_html", side_effect=[lista_servicos("/pt-br/servicos/a"), URLError("rede"), lista_servicos()]
        ):
            saida = Path(pasta) / "orgao.jsonl"
            self.assertEqual(scrapper.coletar_orgao(ORGAOS[0], saida, intervalo=0), (0, 1))
            self.assertFalse(saida.exists())

    def test_arquivo_existente_com_conteudo_e_preservado(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(scrapper, "baixar_html") as baixar:
            saida = Path(pasta) / "orgao.jsonl"
            saida.write_text('{"original": true}\n', encoding="utf-8")
            with self.assertRaises(FileExistsError):
                scrapper.coletar_orgao(ORGAOS[0], saida, intervalo=0)
            self.assertEqual(saida.read_text(), '{"original": true}\n')
            baixar.assert_not_called()

    def test_arquivo_existente_vazio_permite_nova_coleta(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper, "baixar_html", side_effect=pagina_falsa
        ), patch.object(scrapper.config, "FUSO_HORARIO", "UTC"):
            saida = Path(pasta) / "orgao.jsonl"
            saida.touch()
            self.assertEqual(scrapper.coletar_orgao(ORGAOS[0], saida, intervalo=0), (1, 0))
            registro = json.loads(saida.read_text())
            self.assertEqual(datetime.fromisoformat(registro["data_coleta"]).utcoffset(), timedelta(0))


class BatchTests(unittest.TestCase):
    def test_grava_apenas_lotes_completos_e_resto_ao_final(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(scrapper.config, "TAMANHO_BATCH", 2):
            saida = Path(pasta) / "servicos.jsonl"
            with scrapper.arquivo_servicos(saida) as gravador:
                gravador.adicionar({"nome_servico": "Primeiro"})
                self.assertEqual(saida.read_text(), "")
                gravador.adicionar({"nome_servico": "Segundo"})
                self.assertEqual(len(saida.read_text().splitlines()), 2)
                gravador.adicionar({"nome_servico": "Terceiro"})
                self.assertEqual(len(saida.read_text().splitlines()), 2)
            registros = [json.loads(linha) for linha in saida.read_text().splitlines()]
            self.assertEqual([r["id"] for r in registros], [1, 2, 3])

    def test_lote_incompleto_e_salvo_na_interrupcao(self):
        with tempfile.TemporaryDirectory() as pasta:
            saida = Path(pasta) / "servicos.jsonl"
            with self.assertRaises(KeyboardInterrupt):
                with scrapper.arquivo_servicos(saida) as gravador:
                    gravador.adicionar({"nome_servico": "Coletado"})
                    raise KeyboardInterrupt
            self.assertEqual(json.loads(saida.read_text())["id"], 1)

    def test_lote_compartilhado_entre_orgaos(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper.config, "TAMANHO_BATCH", 2
        ), patch.object(scrapper, "baixar_html", side_effect=pagina_falsa):
            saida = Path(pasta) / "servicos.jsonl"
            with patch.object(scrapper.GravadorServicos, "salvar_lote", autospec=True, side_effect=scrapper.GravadorServicos.salvar_lote) as salvar:
                self.assertEqual(scrapper.coletar_orgaos(LISTA, saida, intervalo=0), (3, 3, 0))
                self.assertEqual(salvar.call_count, 2)

    def test_nome_do_orgao_extraido_da_pagina(self):
        respostas = ['<h1>Ministério de Exemplo (ME)</h1>' + lista_servicos("/pt-br/servicos/a"), SERVICO, lista_servicos()]
        with tempfile.TemporaryDirectory() as pasta, patch.object(scrapper, "baixar_html", side_effect=respostas):
            saida = Path(pasta) / "servicos.jsonl"
            scrapper.coletar_orgao(ORGAOS[0], saida, intervalo=0)
            self.assertEqual(json.loads(saida.read_text())["orgao"], "Ministério de Exemplo (ME)")

    def test_tamanho_invalido_nao_cria_arquivo(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(scrapper.config, "TAMANHO_BATCH", 0):
            saida = Path(pasta) / "servicos.jsonl"
            with self.assertRaises(ValueError):
                with scrapper.arquivo_servicos(saida):
                    self.fail("Tamanho inválido deveria impedir a gravação")
            self.assertFalse(saida.exists())

    def test_erro_de_escrita_aborta_sem_repetir_lote_parcial(self):
        arquivo = MagicMock()
        arquivo.writelines.side_effect = OSError("disco cheio")
        gravador = scrapper.GravadorServicos(arquivo, 1)
        with self.assertRaises(OSError):
            gravador.adicionar({"nome_servico": "Serviço"})
        gravador.salvar_lote()
        arquivo.writelines.assert_called_once()


class RequisicaoTests(unittest.TestCase):
    @patch.object(scrapper.time, "sleep")
    @patch.object(scrapper, "urlopen")
    def test_sucesso_na_terceira_tentativa(self, abrir, pausa):
        resposta = MagicMock()
        resposta.__enter__.return_value = resposta
        resposta.headers.get_content_charset.return_value = "utf-8"
        resposta.read.return_value = "<p>Órgão</p>".encode()
        abrir.side_effect = [TimeoutError(), URLError("rede"), resposta]
        self.assertEqual(scrapper.baixar_html(LISTA), "<p>Órgão</p>")
        self.assertEqual(abrir.call_count, 3)
        self.assertEqual(pausa.call_count, 3)
        for chamada in abrir.call_args_list:
            self.assertEqual(chamada.kwargs["timeout"], 5)

    @patch.object(scrapper.time, "sleep")
    @patch.object(scrapper, "urlopen", side_effect=TimeoutError())
    def test_nao_existe_quarta_tentativa(self, abrir, pausa):
        with self.assertRaises(TimeoutError):
            scrapper.baixar_html(LISTA)
        self.assertEqual(abrir.call_count, 3)


class LogTests(unittest.TestCase):
    def test_persiste_mensagens_e_acumula_execucoes(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper.config, "SAIDA_LOG", Path(pasta) / "scrapper.log"
        ):
            for mensagem in ("Primeira execução", "Segunda execução"):
                with scrapper.arquivo_log(), redirect_stderr(io.StringIO()):
                    scrapper.registrar(mensagem)
            conteudo = scrapper.config.SAIDA_LOG.read_text(encoding="utf-8")
            self.assertIn("Primeira execução", conteudo)
            self.assertIn("Segunda execução", conteudo)
            self.assertEqual(conteudo.count("Início da execução"), 2)
            self.assertRegex(conteudo, r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}-03:00")

    def test_persiste_retry_e_tipo_do_erro(self):
        with tempfile.TemporaryDirectory() as pasta, patch.object(
            scrapper.config, "SAIDA_LOG", Path(pasta) / "scrapper.log"
        ), patch.object(scrapper.time, "sleep"), patch.object(
            scrapper, "urlopen", side_effect=TimeoutError()
        ), scrapper.arquivo_log(), redirect_stderr(io.StringIO()):
            with self.assertRaises(TimeoutError):
                scrapper.baixar_html(LISTA)
            conteudo = scrapper.config.SAIDA_LOG.read_text(encoding="utf-8")
            self.assertEqual(conteudo.count("Nova tentativa"), 2)
            self.assertIn("TimeoutError", conteudo)

    def test_orgao_sem_servicos_e_tempo_total_ficam_no_log(self):
        with tempfile.TemporaryDirectory() as pasta, patch.multiple(
            scrapper.config, SAIDA_LOG=Path(pasta) / "scrapper.log",
            SAIDA=Path(pasta) / "servicos.jsonl", ORIGEM=LISTA, MAX_ORGAOS=1,
        ), patch.object(
            scrapper, "baixar_html", side_effect=[lista_orgaos(ORGAOS[0]), lista_servicos()]
        ), redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            self.assertEqual(scrapper.main(), 0)
            conteudo = scrapper.config.SAIDA_LOG.read_text(encoding="utf-8")
            self.assertIn("Órgão sem serviços encontrados", conteudo)
            self.assertIn("Tempo total da coleta", conteudo)
            self.assertIn("Órgãos visitados: 1; salvos: 0; falhas: 0", conteudo)
            self.assertIn("Fim da execução", conteudo)


class CronometroTests(unittest.TestCase):
    def test_mostra_total_em_horas_minutos_segundos(self):
        saida = io.StringIO()
        with patch.object(scrapper.time, "perf_counter", side_effect=[10, 3671]), patch.object(
            scrapper, "_executar_coleta", return_value=0
        ), redirect_stderr(saida):
            self.assertEqual(scrapper.main(), 0)
        self.assertIn("Tempo total da coleta: 01:01:01", saida.getvalue())

    def test_mostra_total_quando_usuario_interrompe(self):
        saida = io.StringIO()
        with patch.object(scrapper.time, "perf_counter", side_effect=[10, 15]), patch.object(
            scrapper, "_executar_coleta", side_effect=KeyboardInterrupt
        ), redirect_stderr(saida):
            with self.assertRaises(KeyboardInterrupt):
                scrapper.main()
        self.assertIn("Tempo total da coleta: 00:00:05", saida.getvalue())

    def test_atualiza_durante_a_coleta(self):
        atualizou = threading.Event()

        def registrar(texto, **kwargs):
            if texto.startswith("Tempo decorrido:"):
                atualizou.set()

        with patch.object(scrapper.config, "INTERVALO_CRONOMETRO", 0.01), patch(
            "builtins.print", side_effect=registrar
        ):
            with scrapper.cronometro():
                self.assertTrue(atualizou.wait(timeout=1))


class ConfigTests(unittest.TestCase):
    def test_saida_none_salva_em_dados_brutos(self):
        with patch.multiple(scrapper.config, ORIGEM=LISTA, SAIDA=None), patch.object(
            scrapper, "coletar_orgaos", return_value=(0, 0, 0)
        ) as coletar, redirect_stdout(io.StringIO()):
            self.assertEqual(scrapper.main(), 0)
            self.assertEqual(coletar.call_args.args[1], scrapper.config.DIR_DADOS / "brutos" / "servicos.jsonl")

    def test_main_aplica_parametros_do_config(self):
        with patch.multiple(
            scrapper.config, ORIGEM=LISTA, SAIDA=Path("json/teste"),
            MAX_ORGAOS=2, MAX_PAGINAS=3, INTERVALO=0.5,
        ), patch.object(scrapper, "coletar_orgaos", return_value=(2, 10, 0)) as coletar, redirect_stdout(io.StringIO()):
            self.assertEqual(scrapper.main(), 0)
            coletar.assert_called_once_with(
                LISTA, scrapper.config.RAIZ_PROJETO / "json/teste",
                2, 0.5, 3,
            )

    def test_execucao_como_script_sem_argumentos(self):
        with tempfile.TemporaryDirectory() as pasta:
            origem = Path(pasta) / "servico.html"
            origem.write_text(SERVICO, encoding="utf-8")
            saida = io.StringIO()
            with patch.multiple(scrapper.config, ORIGEM=str(origem), MAX_ORGAOS=None), patch.dict(
                sys.modules, {"config": scrapper.config}
            ), patch.object(sys, "argv", [scrapper.__file__]), redirect_stdout(saida):
                with self.assertRaises(SystemExit) as resultado:
                    runpy.run_path(scrapper.__file__, run_name="__main__")
            self.assertEqual(resultado.exception.code, 0)
            self.assertEqual(json.loads(saida.getvalue())["nome_servico"], "Nome do serviço")

    @patch.object(scrapper.time, "sleep")
    @patch.object(scrapper, "urlopen", side_effect=TimeoutError())
    def test_requisicoes_respeitam_config(self, abrir, pausa):
        with patch.multiple(scrapper.config, TIMEOUT=2.5, NOVAS_TENTATIVAS=1):
            with self.assertRaises(TimeoutError):
                scrapper.baixar_html(LISTA, intervalo=0.25)
        self.assertEqual(abrir.call_count, 2)
        for chamada in abrir.call_args_list:
            self.assertEqual(chamada.kwargs["timeout"], 2.5)
        self.assertEqual(pausa.call_args_list, [unittest.mock.call(0.25)] * 2)


if __name__ == "__main__":
    unittest.main()
