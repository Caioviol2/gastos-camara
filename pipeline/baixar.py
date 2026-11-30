"""Etapa 1: baixa os arquivos anuais da Cota Parlamentar (CEAP).

A Câmara publica um arquivo por ano em
    https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip
atualizado diariamente. Baixamos o .zip, extraímos o CSV e guardamos em
data/raw/Ano-{ano}.csv.
"""

from __future__ import annotations

import io
import logging
import time
import zipfile
from pathlib import Path

import requests

from pipeline.config import PASTA_RAW, URL_COTA

log = logging.getLogger(__name__)
TENTATIVAS = 3


def _baixar_bytes(url: str, sessao: requests.Session) -> bytes:
    ultimo_erro: Exception | None = None
    for tentativa in range(1, TENTATIVAS + 1):
        try:
            resposta = sessao.get(url, timeout=120)
            resposta.raise_for_status()
            return resposta.content
        except requests.RequestException as erro:
            ultimo_erro = erro
            status = getattr(getattr(erro, "response", None), "status_code", None)
            if status == 404:
                break  # ano ainda não publicado: não adianta insistir
            if tentativa < TENTATIVAS:
                time.sleep(5 * tentativa)
    raise RuntimeError(f"falha ao baixar {url}: {ultimo_erro}")


def extrair_csv(conteudo_zip: bytes, destino: Path) -> Path:
    """Extrai o único .csv do zip para `destino`."""
    with zipfile.ZipFile(io.BytesIO(conteudo_zip)) as arquivo_zip:
        csvs = [n for n in arquivo_zip.namelist() if n.lower().endswith(".csv")]
        if len(csvs) != 1:
            raise RuntimeError(f"esperava 1 CSV dentro do zip, encontrei {len(csvs)}: {csvs}")
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_bytes(arquivo_zip.read(csvs[0]))
    return destino


def baixar_ano(ano: int, pasta: Path = PASTA_RAW, sessao: requests.Session | None = None) -> Path:
    sessao = sessao or requests.Session()
    url = URL_COTA.format(ano=ano)
    log.info("Baixando %s", url)
    destino = extrair_csv(_baixar_bytes(url, sessao), pasta / f"Ano-{ano}.csv")
    log.info("Salvo em %s (%.1f MB)", destino, destino.stat().st_size / 1e6)
    return destino


def baixar(anos: list[int], pasta: Path = PASTA_RAW) -> list[Path]:
    sessao = requests.Session()
    sessao.headers["User-Agent"] = "gastos-camara (github.com/Caioviol2/gastos-camara)"
    return [baixar_ano(ano, pasta, sessao) for ano in anos]
