import json
import random
from urllib.parse import urldefrag

if __package__:
    from . import config
else:
    import config

ENTRADA = config.DIR_DADOS / "processados" / "servicos_sem_duplicatas.jsonl"
SAIDA = config.DIR_DADOS / "particoes"

SEMENTE = 42
N_VALIDACAO = 200
N_TESTE = 200

registros = [
    json.loads(linha)
    for linha in ENTRADA.read_text(encoding="utf-8").splitlines()
    if linha.strip()
]

# Confere que uma mesma página não aparece mais de uma vez.
urls = [
    urldefrag(r["url"].strip()).url.rstrip("/")
    for r in registros
]
if len(set(urls)) != len(urls):
    raise ValueError("Existem páginas repetidas no corpus.")

if len(registros) <= N_VALIDACAO + N_TESTE:
    raise ValueError("Corpus insuficiente para os tamanhos escolhidos.")

registros.sort(key=lambda r: r["id"])
random.Random(SEMENTE).shuffle(registros)

particoes = {
    "validacao": registros[:N_VALIDACAO],
    "teste": registros[N_VALIDACAO:N_VALIDACAO + N_TESTE],
    "candidatos": registros[N_VALIDACAO + N_TESTE:],
}

# Impede sobrescrever uma divisão já realizada.
SAIDA.mkdir(exist_ok=False)

for nome, exemplos in particoes.items():
    with (SAIDA / f"{nome}.jsonl").open("w", encoding="utf-8") as arquivo:
        for exemplo in exemplos:
            arquivo.write(json.dumps(exemplo, ensure_ascii=False) + "\n")
    print(f"{nome}: {len(exemplos)}")

configuracao = {
    "semente": SEMENTE,
    "quantidades": {nome: len(dados) for nome, dados in particoes.items()},
}
(SAIDA / "divisao.json").write_text(
    json.dumps(configuracao, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
