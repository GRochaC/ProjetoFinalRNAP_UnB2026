"""Remove duplicatas da análise e calcula estatísticas dos serviços por órgão."""

import json
from collections import defaultdict
from pathlib import Path
from statistics import mean, pstdev
from urllib.parse import urldefrag

if __package__:
    from . import config
else:
    import config


def analisar_servicos(
    entrada: Path | None = None,
    saida: Path | None = None,
    saida_sem_duplicatas: Path | None = None,
) -> list[dict]:
    """Gera analise.jsonl e uma cópia do corpus sem duplicatas.

    Mantém a primeira ocorrência de cada URL ou par (título, definição).
    Na comparação textual, apenas espaços e quebras são normalizados.
    O tamanho é len(título + '\\n\\n' + definição), em caracteres Unicode.
    Usa desvio padrão populacional e proporção entre 0 e 1, após deduplicar.
    O arquivo de entrada e os IDs originais são preservados.
    """
    base = config.RAIZ_PROJETO
    entrada = base / Path(entrada or config.ENTRADA_ANALISE or "data/brutos/servicos.jsonl")
    saida = base / Path(saida or config.SAIDA_ANALISE or "data/processados/analise.jsonl")
    saida_sem_duplicatas = base / Path(
        saida_sem_duplicatas or config.SAIDA_SEM_DUPLICATAS or "data/processados/servicos_sem_duplicatas.jsonl"
    )
    if len({p.resolve() for p in (entrada, saida, saida_sem_duplicatas)}) != 3:
        raise ValueError("Entrada, análise e corpus sem duplicatas devem ter caminhos distintos.")

    # Lê e valida antes de escrever, evitando substituir saídas por uma análise parcial.
    registros = []
    for numero, linha in enumerate(entrada.read_text(encoding="utf-8").splitlines(), 1):
        if not linha.strip():
            continue
        try:
            registro = json.loads(linha)
        except json.JSONDecodeError as erro:
            raise ValueError(f"JSON inválido em {entrada}, linha {numero}: {erro}") from erro
        if not isinstance(registro, dict) or any(
            not isinstance(registro.get(campo), str) or not registro[campo].strip()
            for campo in ("nome_servico", "o_que_e", "orgao", "url")
        ):
            raise ValueError(f"Campos obrigatórios ausentes ou vazios em {entrada}, linha {numero}.")
        registros.append(registro)

    por_url = {}
    por_texto = {}
    unicos = []
    tamanhos = defaultdict(list)
    for registro in registros:
        url = urldefrag(registro["url"].strip()).url.rstrip("/")
        chave_texto = tuple(" ".join(registro[campo].split()) for campo in ("nome_servico", "o_que_e"))
        original = por_url.get(url)
        motivo = "URL repetida"
        if original is None:
            original = por_texto.get(chave_texto)
            motivo = "título e definição iguais"
        if original is not None:
            print(
                f"Duplicata excluída ({motivo}): "
                f"id={registro.get('id')}, órgão={registro['orgao']!r}, "
                f"título={registro['nome_servico']!r}, URL={registro['url']} | "
                f"mantido: id={original.get('id')}, órgão={original['orgao']!r}, URL={original['url']}"
            )
            continue
        por_url[url] = registro
        por_texto[chave_texto] = registro
        unicos.append(registro)
        texto = registro["nome_servico"] + "\n\n" + registro["o_que_e"]
        tamanhos[registro["orgao"]].append(len(texto))

    analise = [
        {
            "orgao": orgao,
            "quantidade_servicos": len(valores),
            "tamanho_medio_texto_caracteres": mean(valores),
            "desvio_padrao_texto_caracteres": pstdev(valores),
            "proporcao": len(valores) / len(unicos),
        }
        for orgao, valores in sorted(tamanhos.items(), key=lambda item: (-len(item[1]), item[0]))
    ]
    for destino, dados in ((saida, analise), (saida_sem_duplicatas, unicos)):
        destino.parent.mkdir(parents=True, exist_ok=True)
        with destino.open("w", encoding="utf-8") as arquivo:
            for registro in dados:
                arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")

    print(f"Lidos: {len(registros)}; únicos: {len(unicos)}; duplicatas excluídas: {len(registros) - len(unicos)}.")
    print(f"Órgãos: {len(analise)}; análise: {saida}; corpus sem duplicatas: {saida_sem_duplicatas}.")
    return analise


if __name__ == "__main__":
    analisar_servicos()
