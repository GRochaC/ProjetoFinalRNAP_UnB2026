"""Snapshots verificados no Drive, sem rename remoto; escrita atômica só local."""

import hashlib
import json
import os
import shutil
import tempfile
import time
import uuid
from itertools import islice
from pathlib import Path


INICIAIS = ("execucao.json", "ambiente.json", "pip_freeze.txt")
EPOCA = (*INICIAIS, "melhor.pt", "ultimo.pt", "historico.json")
FINAIS = (*INICIAIS, "melhor.pt", "historico.json", "limiares.json", "previsoes_validacao.jsonl")


def sha256(caminho):
    with Path(caminho).open("rb") as arquivo:
        return hashlib.file_digest(arquivo, "sha256").hexdigest()


def copiar_verificado(origem, destino):
    shutil.copyfile(origem, destino)
    digest = sha256(origem)
    if sha256(destino) != digest:
        raise OSError(f"Hash divergente na cópia: {destino}")
    return digest


def escrever_verificado(caminho, valor):
    conteudo = json.dumps(valor, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    caminho.write_text(conteudo, encoding="utf-8")
    if caminho.read_text(encoding="utf-8") != conteudo:
        raise OSError(f"Metadados incompletos: {caminho}")


class Persistencia:
    """Guarda duas épocas durante o treino e uma após publicação final validada.

    Um snapshot só é recuperável após todos os arquivos terem sido copiados,
    lidos novamente, conferidos e relacionados em snapshot.json. Não depende de
    rename no sistema de arquivos do Drive. O snapshot anterior permanece válido
    quando uma cópia ou a escrita do manifesto falha.
    """

    def __init__(self, trabalho, remoto, tentativas=3, espera=2):
        self.trabalho, self.remoto = Path(trabalho), Path(remoto)
        if self.trabalho.resolve() == self.remoto.resolve():
            raise ValueError("O trabalho deve ocorrer em disco local separado do Drive")
        self.snapshots = self.remoto / "_snapshots"
        self.tentativas, self.espera = tentativas, espera
        self.remoto.mkdir(parents=True, exist_ok=True)
        self.snapshots.mkdir(exist_ok=True)
        self.hash_codigo = sha256(Path(__file__))
        self._conferidos = {}

    def repetir(self, acao):
        for tentativa in range(1, self.tentativas + 1):
            try:
                return acao()
            except (OSError, ValueError) as erro:
                print(f"Falha de sincronização ({tentativa}/{self.tentativas}): {erro}", flush=True)
                if tentativa == self.tentativas:
                    raise OSError(
                        f"Sincronização não concluída. Checkpoints locais preservados em {self.trabalho}; "
                        "não encerre a sessão. Libere espaço/reconecte o Drive e repita a célula."
                    ) from erro
                time.sleep(self.espera)

    def iniciar(self):
        def acao():
            assinatura = sha256(self.trabalho / "execucao.json")
            marcador = self.remoto / "inicio.json"
            if marcador.exists():
                if json.loads(marcador.read_text())["execucao_sha256"] != assinatura:
                    raise ValueError("A pasta do Drive pertence a outra execução/configuração")
            else:
                escrever_verificado(marcador, {"versao_salvamento": 2, "execucao_sha256": assinatura})
        self.repetir(acao)

    def validar_manifesto(self, pasta, nome, arquivos):
        manifesto = json.loads((pasta / nome).read_text(encoding="utf-8"))
        if manifesto["versao_salvamento"] != 2 or set(manifesto["arquivos_sha256"]) != set(arquivos):
            raise ValueError("Manifesto incompleto ou versão incompatível")
        for arquivo, digest in manifesto["arquivos_sha256"].items():
            if sha256(pasta / arquivo) != digest:
                raise ValueError(f"Snapshot incompleto ou corrompido: {pasta / arquivo}")
        if manifesto["execucao_sha256"] != sha256(pasta / "execucao.json"):
            raise ValueError("Contrato divergente no snapshot")
        return manifesto

    def validos(self, usar_cache=False):
        candidatos = []
        for pasta in self.snapshots.glob("epoca_*"):
            try:
                manifesto = json.loads((pasta / "snapshot.json").read_text(encoding="utf-8"))
                epoca = manifesto["epoca"]
                if type(epoca) is int and epoca > 0:
                    candidatos.append((epoca, pasta.name, pasta))
            except (OSError, ValueError, KeyError, TypeError):
                continue
        # Primeiro valida a época mais recente; cópias parciais nunca são usadas.
        for _, _, pasta in sorted(candidatos, reverse=True):
            try:
                manifesto = json.loads((pasta / "snapshot.json").read_text())
                if not usar_cache or self._conferidos.get(pasta) != manifesto:
                    manifesto = self.validar_manifesto(pasta, "snapshot.json", EPOCA)
                self._conferidos[pasta] = manifesto
                yield pasta, manifesto
            except (OSError, ValueError, KeyError, TypeError) as erro:
                print(f"Ignorando snapshot inválido: {pasta.name}: {erro}", flush=True)

    def limpar(self, manter):
        # Só remove diretórios criados por esta classe, depois de manter snapshots
        # já verificados. Nenhum arquivo do experimento v1 é acessado.
        validos = list(islice(self.validos(usar_cache=True), manter))
        protegidos = {p for p, _ in validos[:manter]}
        if not protegidos:
            return
        for pasta in self.snapshots.glob("epoca_*"):
            if pasta in protegidos or not pasta.is_dir() or pasta.is_symlink():
                continue
            try:
                shutil.rmtree(pasta)
            except OSError as erro:
                print(f"Não foi possível limpar {pasta}; confira o espaço no Drive: {erro}", flush=True)

    def salvar_epoca(self, epoca):
        self.iniciar()

        def acao():
            pasta = self.snapshots / f"epoca_{epoca:04d}_{uuid.uuid4().hex}"
            pasta.mkdir()
            hashes = {nome: copiar_verificado(self.trabalho / nome, pasta / nome) for nome in EPOCA}
            manifesto = {"versao_salvamento": 2, "epoca": epoca,
                         "execucao_sha256": hashes["execucao.json"], "arquivos_sha256": hashes,
                         "persistencia_codigo_sha256": self.hash_codigo}
            # Marcador de commit escrito por último, sem os.replace no Drive.
            escrever_verificado(pasta / "snapshot.json", manifesto)
            # As cópias já foram verificadas por leitura completa acima. Guarda
            # a conferência para não reler GB de gerações imutáveis na limpeza.
            self._conferidos[pasta] = manifesto
            return pasta

        resultado = self.repetir(acao)
        self.limpar(manter=2)
        print(f"Época {epoca}: snapshot conferido no Drive.", flush=True)
        return resultado

    def restaurar(self):
        """Restaura uma publicação final ou o snapshot íntegro mais recente."""
        if self.trabalho.exists():
            if not (self.trabalho / "execucao.json").is_file():
                raise ValueError("Pasta local existente sem contrato; use outra pasta local")
            print(f"Mantendo progresso local em {self.trabalho}.", flush=True)
            return "local"
        final = None
        try:
            final = self.validar_manifesto(self.remoto, "publicacao.json", (*FINAIS, "salvamento.json", "concluida.json"))
        except (OSError, ValueError, KeyError, TypeError):
            pass
        if final is not None:
            origem, manifesto = self.remoto, final
        else:
            candidato = next(self.validos(), None)
            if candidato is None:
                if (self.remoto / "concluida.json").exists():
                    raise ValueError("Publicação final inválida e sem snapshot recuperável; preserve o Drive")
                if any(self.snapshots.glob("epoca_*/snapshot.json")):
                    raise ValueError("Há snapshots registrados, mas nenhum íntegro; não será reiniciado do zero")
                # Nenhuma época chegou a ser confirmada no Drive.
                print("Nenhuma época persistida: iniciando execução local.", flush=True)
                return "nova"
            origem, manifesto = candidato
        self.trabalho.parent.mkdir(parents=True, exist_ok=True)
        temporaria = Path(tempfile.mkdtemp(prefix=".restauracao_", dir=self.trabalho.parent))
        try:
            for nome in manifesto["arquivos_sha256"]:
                copiar_verificado(origem / nome, temporaria / nome)
            # Rename permitido apenas no disco local.
            os.replace(temporaria, self.trabalho)
        except BaseException:
            shutil.rmtree(temporaria, ignore_errors=True)
            raise
        print(f"Progresso restaurado de {origem.name} para o disco local.", flush=True)
        return "final" if final is not None else "snapshot"

    def publicar(self):
        resumo = json.loads((self.trabalho / "concluida.json").read_text())
        if sha256(self.trabalho / "melhor.pt") != resumo["checkpoint_sha256"]:
            raise ValueError("Melhor checkpoint local difere do resumo")
        self.iniciar()

        def acao():
            hashes = {nome: copiar_verificado(self.trabalho / nome, self.remoto / nome) for nome in FINAIS}
            salvamento = {"versao_salvamento": 2, "trabalho": "disco local do Colab",
                          "sincronizacao": "fim de cada época, com hashes e marcador de commit por último",
                          "retencao": "dois snapshots ativos; um após publicação final conferida",
                          "persistencia_codigo_sha256": self.hash_codigo,
                          "wrapper_codigo_sha256": sha256(Path(__file__).with_name("treinar_colab_seguro.py")),
                          "checkpoint_sha256": resumo["checkpoint_sha256"]}
            escrever_verificado(self.remoto / "salvamento.json", salvamento)
            hashes["salvamento.json"] = sha256(self.remoto / "salvamento.json")
            hashes["concluida.json"] = copiar_verificado(self.trabalho / "concluida.json", self.remoto / "concluida.json")
            publicar = {"versao_salvamento": 2, "execucao_sha256": hashes["execucao.json"], "arquivos_sha256": hashes}
            escrever_verificado(self.remoto / "publicacao.json", publicar)
            self.validar_manifesto(self.remoto, "publicacao.json", (*FINAIS, "salvamento.json", "concluida.json"))

        self.repetir(acao)
        self.limpar(manter=1)
        print(f"Resultado final conferido e publicado em {self.remoto}.", flush=True)
