"""Configurações de coleta e análise. Caminhos relativos partem da raiz do projeto."""

from pathlib import Path


RAIZ_PROJETO = Path(__file__).resolve().parent.parent
DIR_DADOS = RAIZ_PROJETO / "data"

# URL da lista de órgãos, de um órgão específico ou caminho de um HTML local.
ORIGEM = "https://www.gov.br/pt-br/servicos"

# None salva em data/brutos/servicos.jsonl.
# Para personalizar: SAIDA = Path("data/brutos/outra_coleta.jsonl").
# Caminhos relativos, inclusive ORIGEM quando for um HTML, partem da raiz do projeto.
SAIDA: Path | None = None
SAIDA_LOG: Path | None = None  # None usa logs/scrapper.log (acumula execuções).
TAMANHO_BATCH = 50  # Serviços por gravação; o lote final incompleto também é salvo.

# None coleta todos os órgãos e todas as páginas de serviços.
MAX_ORGAOS: int | None = None
MAX_PAGINAS: int | None = None  # Páginas de serviços por órgão.

INTERVALO = 1.0  # Pausa em segundos antes de cada tentativa de requisição.
TIMEOUT = 5.0  # Timeout em segundos por operação de rede.
NOVAS_TENTATIVAS = 2  # Além da tentativa inicial.
TAMANHO_PAGINA = 30  # Incremento de b_start:int nos dois níveis de paginação.
USER_AGENT = "RNAP-Corpus/0.1 (pesquisa academica)"
ENCODING_HTML = "utf-8"  # HTML local e fallback quando o servidor não informa.
FUSO_HORARIO = "America/Sao_Paulo"  # Fuso da data e hora de coleta de cada serviço.
INTERVALO_CRONOMETRO = 5.0  # Exibe o tempo decorrido a cada tantos segundos.

# Análise exploratória: None usa os caminhos padrão abaixo.
ENTRADA_ANALISE: Path | None = None  # data/brutos/servicos.jsonl
SAIDA_ANALISE: Path | None = None  # data/processados/analise.jsonl
SAIDA_SEM_DUPLICATAS: Path | None = None  # data/processados/servicos_sem_duplicatas.jsonl
