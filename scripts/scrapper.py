"""Coleta títulos, definições e URLs de serviços dos órgãos do gov.br."""

import json
import logging
import re
import sys
import threading
import time
from contextlib import contextmanager
from datetime import datetime
from http.client import HTTPException
from pathlib import Path
from urllib.error import URLError
from urllib.parse import parse_qsl, urlencode, urldefrag, urljoin, urlsplit, urlunsplit
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

from bs4 import BeautifulSoup, NavigableString, Tag

if __package__:
    from . import config
else:
    import config

LOGGER = logging.getLogger(__name__)


def registrar(mensagem, *, file=None, flush=False):
    """Mantém a mensagem no terminal e persiste a mesma mensagem no log."""
    print(mensagem, file=file if file is not None else sys.stderr, flush=flush)
    LOGGER.info(mensagem)


@contextmanager
def arquivo_log():
    caminho = config.RAIZ_PROJETO / Path(config.SAIDA_LOG or "logs/scrapper.log")
    caminho.parent.mkdir(parents=True, exist_ok=True)
    fuso = ZoneInfo(config.FUSO_HORARIO)

    class FormatoLog(logging.Formatter):
        def formatTime(self, record, datefmt=None):
            return datetime.fromtimestamp(record.created, fuso).isoformat(timespec="seconds")

    handler = logging.FileHandler(caminho, mode="a", encoding="utf-8")
    handler.setFormatter(FormatoLog("%(asctime)s [%(levelname)s] %(message)s"))
    nivel_anterior = LOGGER.level
    LOGGER.setLevel(logging.INFO)
    LOGGER.addHandler(handler)
    try:
        LOGGER.info("Início da execução; origem=%s; batch=%s; timeout=%ss; retries=%s",
                    config.ORIGEM, config.TAMANHO_BATCH, config.TIMEOUT, config.NOVAS_TENTATIVAS)
        yield
    except KeyboardInterrupt:
        LOGGER.warning("Execução interrompida pelo usuário.")
        raise
    except Exception:
        LOGGER.exception("Erro não tratado durante a execução.")
        raise
    finally:
        LOGGER.info("Fim da execução.")
        LOGGER.removeHandler(handler)
        handler.close()
        LOGGER.setLevel(nivel_anterior)


def _texto_com_paragrafos(elemento: Tag) -> str:
    """Remove quebras da formatação do HTML e preserva parágrafos e tags br."""
    for tag in elemento.select("script, style, button"):
        tag.decompose()
    # Normaliza o texto antes de inserir as quebras que representam a estrutura.
    for texto in elemento.find_all(string=True):
        if type(texto) is NavigableString:
            texto.replace_with(re.sub(r"\s+", " ", str(texto)))
    for tag in elemento.find_all("br"):
        tag.replace_with("\n")
    for tag in elemento.find_all(
        ["p", "div", "li", "h2", "h3", "h4", "blockquote", "tr"]
    ):
        tag.insert_before("\n\n")
        tag.insert_after("\n\n")

    texto = elemento.get_text()
    texto = "\n".join(re.sub(r"\s+", " ", linha).strip() for linha in texto.splitlines())
    return re.sub(r"\n{3,}", "\n\n", texto).strip()


def extrair_servico(html: str, url: str | None = None) -> dict[str, str]:
    """Retorna nome_servico e o_que_e; lança ValueError se faltarem dados."""
    soup = BeautifulSoup(html, "html.parser")
    titulo = soup.select_one(".visao-servico .header .titulo")
    if titulo is None:
        raise ValueError("Nome do serviço não encontrado no HTML.")
    for nome_popular in titulo.select("span.nomes-populares"):
        nome_popular.decompose()
    nome = " ".join(titulo.stripped_strings)
    nome = nome.replace("\n", " ").replace("\t", "").strip()
    if not nome:
        raise ValueError("O nome do serviço está vazio.")

    # Outros itens da mesma lista contêm seções como 'Quem pode utilizar'.
    for secao in soup.select(".visao-servico .servico-content .col-servico ul.servico > li"):
        rotulo = secao.find(
            string=lambda texto: texto is not None
            and " ".join(texto.split()).casefold() == "o que é?"
        )
        if rotulo is not None:
            rotulo.extract()
            texto = _texto_com_paragrafos(secao)
            if not texto:
                raise ValueError('A seção "O que é?" está vazia.')
            resultado = {"nome_servico": nome, "o_que_e": texto}
            if url is not None:
                resultado["url"] = url
            return resultado

    raise ValueError('Seção "O que é?" não encontrada no HTML.')


def extrair_links_servicos(html: str, url_pagina: str) -> list[str]:
    """Extrai URLs absolutas, sem fragmentos e sem duplicatas, na ordem da lista."""
    soup = BeautifulSoup(html, "html.parser")
    secao = soup.select_one("#content-core section.servicos")
    if secao is None:
        raise ValueError(f"Lista de serviços não encontrada em {url_pagina}")
    links = []
    for link in secao.select("ul.listagem li.item div.titulo a[href]"):
        href = link["href"].strip()
        if not href or href.startswith("#"):
            continue
        url = urldefrag(urljoin(url_pagina, href)).url
        if urlsplit(url).scheme in {"http", "https"}:
            links.append(url)
    return list(dict.fromkeys(links))


def extrair_links_orgaos(html: str, url_pagina: str) -> list[str]:
    """Obtém o href do link que envolve o nome de cada órgão."""
    soup = BeautifulSoup(html, "html.parser")
    formulario = soup.select_one("#content-core form#filtro_busca_orgaos")
    if formulario is None:
        raise ValueError(f"Listagem de órgãos não encontrada em {url_pagina}")
    links = []
    for nome in formulario.select(
        "ul.listagem li.item div.titulo a span.contenttype-orgao"
    ):
        link = nome.find_parent("a")
        href = link.get("href", "").strip()
        if not href or href.startswith("#"):
            continue
        url = urldefrag(urljoin(url_pagina, href)).url
        if urlsplit(url).scheme in {"http", "https"}:
            links.append(url)
    return list(dict.fromkeys(links))


def url_paginada(url_orgao: str, inicio: int) -> str:
    partes = urlsplit(url_orgao)
    parametros = [
        (chave, valor)
        for chave, valor in parse_qsl(partes.query, keep_blank_values=True)
        if chave != "b_start:int"
    ]
    parametros.append(("b_start:int", str(inicio)))
    return urlunsplit(partes._replace(query=urlencode(parametros), fragment=""))


def baixar_html(url: str, intervalo: float = config.INTERVALO) -> str:
    """Usa o timeout e o limite de novas tentativas definidos em config.py."""
    if intervalo < 0:
        raise ValueError("O intervalo deve ser >= 0.")
    requisicao = Request(url, headers={"User-Agent": config.USER_AGENT})
    for tentativa in range(config.NOVAS_TENTATIVAS + 1):
        time.sleep(intervalo)
        try:
            with urlopen(requisicao, timeout=config.TIMEOUT) as resposta:
                encoding = resposta.headers.get_content_charset() or config.ENCODING_HTML
                return resposta.read().decode(encoding)
        except (OSError, HTTPException) as erro:
            if tentativa == config.NOVAS_TENTATIVAS:
                raise
            registrar(f"Nova tentativa {tentativa + 1}/{config.NOVAS_TENTATIVAS} para {url}: {type(erro).__name__}: {erro}", file=sys.stderr)


class GravadorServicos:
    """Atribui IDs sequenciais e compartilha um buffer entre todos os órgãos."""

    def __init__(self, arquivo, tamanho_batch: int):
        if not isinstance(tamanho_batch, int) or tamanho_batch < 1:
            raise ValueError("TAMANHO_BATCH deve ser um inteiro >= 1.")
        self.arquivo = arquivo
        self.tamanho_batch = tamanho_batch
        self.lote: list[str] = []
        self.total = 0

    def adicionar(self, servico: dict):
        registro = {"id": self.total + 1, **servico}
        self.lote.append(json.dumps(registro, ensure_ascii=False) + "\n")
        self.total += 1
        if len(self.lote) >= self.tamanho_batch:
            self.salvar_lote()

    def salvar_lote(self):
        if self.lote:
            lote, self.lote = self.lote, []
            self.arquivo.writelines(lote)
            self.arquivo.flush()
            registrar(f"Batch salvo: {len(lote)} serviços; total: {self.total}", file=sys.stderr)


@contextmanager
def arquivo_servicos(saida: Path):
    """Preserva saídas com conteúdo e salva o último lote mesmo ao interromper."""
    if not isinstance(config.TAMANHO_BATCH, int) or config.TAMANHO_BATCH < 1:
        raise ValueError("TAMANHO_BATCH deve ser um inteiro >= 1.")
    saida.parent.mkdir(parents=True, exist_ok=True)
    if saida.is_file() and saida.stat().st_size == 0:
        saida.unlink()
    criado = False
    try:
        with saida.open("x", encoding="utf-8") as arquivo:
            criado = True
            gravador = GravadorServicos(arquivo, config.TAMANHO_BATCH)
            try:
                yield gravador
            finally:
                gravador.salvar_lote()
    finally:
        if criado and saida.stat().st_size == 0:
            saida.unlink()
            registrar(f"JSONL vazio removido: {saida}", file=sys.stderr)


def _coletar_orgao(
    url_orgao: str,
    gravador: GravadorServicos,
    intervalo: float,
    max_paginas: int | None,
) -> tuple[int, int]:
    fuso = ZoneInfo(config.FUSO_HORARIO)
    visitados: set[str] = set()
    total = falhas = pagina = 0
    nome_orgao = urlsplit(url_orgao).path.rstrip("/").split("/")[-1]
    while max_paginas is None or pagina < max_paginas:
        url_lista = url_paginada(url_orgao, pagina * config.TAMANHO_PAGINA)
        registrar(f"Listagem: {url_lista}", file=sys.stderr)
        html = baixar_html(url_lista, intervalo)
        if pagina == 0:
            titulo_orgao = BeautifulSoup(html, "html.parser").select_one("h1")
            if titulo_orgao is not None and titulo_orgao.get_text(strip=True):
                nome_orgao = " ".join(titulo_orgao.get_text(" ").split())
        links = extrair_links_servicos(html, url_lista)
        novos = [url for url in links if url not in visitados]
        if not novos:
            if pagina == 0:
                registrar(f"Órgão sem serviços encontrados: {nome_orgao}; URL={url_orgao}")
            break
        for url in novos:
            visitados.add(url)
            try:
                html_servico = baixar_html(url, intervalo)
                data_coleta = datetime.now(fuso).isoformat(timespec="seconds")
                servico = extrair_servico(html_servico, url)
            except (OSError, HTTPException, UnicodeError, ValueError) as erro:
                falhas += 1
                registrar(f"Falha em {url}: {type(erro).__name__}: {erro}", file=sys.stderr)
                continue
            servico.update(orgao=nome_orgao, url_orgao=url_orgao, data_coleta=data_coleta)
            gravador.adicionar(servico)
            total += 1
            registrar(f"[{gravador.total}] {servico['nome_servico']}", file=sys.stderr)
        pagina += 1
    return total, falhas


def coletar_orgao(
    url_orgao: str,
    saida: Path,
    intervalo: float = config.INTERVALO,
    max_paginas: int | None = None,
) -> tuple[int, int]:
    """Coleta um único órgão usando o mesmo formato e gravação em batches."""
    if intervalo < 0 or (max_paginas is not None and max_paginas < 1):
        raise ValueError("Use intervalo >= 0 e max_paginas >= 1.")
    with arquivo_servicos(saida) as gravador:
        return _coletar_orgao(url_orgao, gravador, intervalo, max_paginas)


def coletar_orgaos(
    url_lista: str,
    saida: Path,
    max_orgaos: int | None = None,
    intervalo: float = config.INTERVALO,
    max_paginas: int | None = None,
) -> tuple[int, int, int]:
    """Percorre a lista paginada e salva todos os órgãos no mesmo JSONL.

    max_orgaos limita os órgãos visitados, inclusive os que falharem.
    max_paginas limita as páginas de serviços de cada órgão.
    Retorna órgãos visitados, serviços salvos e falhas.
    """
    if max_orgaos is not None and max_orgaos < 1:
        raise ValueError("Use max_orgaos >= 1.")
    if intervalo < 0 or (max_paginas is not None and max_paginas < 1):
        raise ValueError("Use intervalo >= 0 e max_paginas >= 1.")
    visitados: set[str] = set()
    falhas = pagina = 0
    with arquivo_servicos(saida) as gravador:
        while max_orgaos is None or len(visitados) < max_orgaos:
            url_pagina = url_paginada(url_lista, pagina * config.TAMANHO_PAGINA)
            registrar(f"Órgãos: {url_pagina}", file=sys.stderr)
            links = extrair_links_orgaos(baixar_html(url_pagina, intervalo), url_pagina)
            novos = [url for url in links if url not in visitados]
            if not novos:
                break
            for url in novos:
                if max_orgaos is not None and len(visitados) >= max_orgaos:
                    break
                visitados.add(url)
                try:
                    _, erros = _coletar_orgao(url, gravador, intervalo, max_paginas)
                except (URLError, TimeoutError, HTTPException, UnicodeError, ValueError) as erro:
                    falhas += 1
                    registrar(f"Falha no órgão {url}: {type(erro).__name__}: {erro}", file=sys.stderr)
                    continue
                falhas += erros
            pagina += 1
    return len(visitados), gravador.total, falhas


@contextmanager
def cronometro():
    """Mostra o tempo durante a coleta e o total, inclusive em interrupções."""
    inicio = time.perf_counter()
    parar = threading.Event()

    def duracao():
        segundos = int(time.perf_counter() - inicio)
        horas, resto = divmod(segundos, 3600)
        minutos, segundos = divmod(resto, 60)
        return f"{horas:02d}:{minutos:02d}:{segundos:02d}"

    def atualizar():
        while not parar.wait(config.INTERVALO_CRONOMETRO):
            registrar(f"Tempo decorrido: {duracao()}", file=sys.stderr, flush=True)

    relogio = threading.Thread(target=atualizar, daemon=True)
    relogio.start()
    try:
        yield
    finally:
        parar.set()
        relogio.join()
        registrar(f"Tempo total da coleta: {duracao()}", file=sys.stderr, flush=True)


def _executar_coleta() -> int:
    """Executa a coleta usando exclusivamente os parâmetros de config.py."""
    base = config.RAIZ_PROJETO
    origem = str(config.ORIGEM)
    saida = base / Path(config.SAIDA or "data/brutos/servicos.jsonl")
    try:
        if config.INTERVALO < 0 or config.TIMEOUT <= 0:
            raise ValueError("Use INTERVALO >= 0 e TIMEOUT > 0 em config.py.")
        for nome in ("NOVAS_TENTATIVAS", "TAMANHO_PAGINA", "TAMANHO_BATCH", "MAX_ORGAOS", "MAX_PAGINAS"):
            valor = getattr(config, nome)
            minimo = 0 if nome == "NOVAS_TENTATIVAS" else 1
            if valor is None and nome in {"MAX_ORGAOS", "MAX_PAGINAS"}:
                continue
            if not isinstance(valor, int) or valor < minimo:
                raise ValueError(f"{nome} deve ser um inteiro >= {minimo} em config.py.")
        if urlsplit(origem).scheme in {"http", "https"}:
            caminho = urlsplit(origem).path.rstrip("/")
            if caminho in {"/pt-br/orgaos", "/pt-br/servicos"}:
                orgaos, total, falhas = coletar_orgaos(
                    origem, saida, config.MAX_ORGAOS, config.INTERVALO, config.MAX_PAGINAS
                )
                registrar(f"Órgãos visitados: {orgaos}; salvos: {total}; falhas: {falhas}; arquivo: {saida}", file=sys.stdout)
                return 1 if falhas else 0
            if config.MAX_ORGAOS is not None:
                raise ValueError("MAX_ORGAOS requer ORIGEM com a URL da lista de órgãos.")
            total, falhas = coletar_orgao(origem, saida, config.INTERVALO, config.MAX_PAGINAS)
            registrar(f"Salvos: {total}; falhas: {falhas}; arquivo: {saida}", file=sys.stdout)
            return 1 if falhas else 0
        resultado = extrair_servico((base / origem).read_text(encoding=config.ENCODING_HTML))
        print(json.dumps(resultado, ensure_ascii=False, indent=2))
        return 0
    except (OSError, HTTPException, UnicodeError, ValueError) as erro:
        registrar(f"Coleta interrompida: {type(erro).__name__}: {erro}", file=sys.stderr)
        return 1


def main() -> int:
    with arquivo_log():
        if config.INTERVALO_CRONOMETRO <= 0:
            registrar("INTERVALO_CRONOMETRO deve ser > 0 em config.py.")
            return 1
        with cronometro():
            resultado = _executar_coleta()
        LOGGER.info("Código de saída: %s", resultado)
        return resultado


if __name__ == "__main__":
    raise SystemExit(main())
