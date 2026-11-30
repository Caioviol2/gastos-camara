"""Etapa 4: lê os marts do DuckDB e gera o painel (site/index.html).

Os dados vão embutidos no HTML como JSON. Assim o painel é um arquivo só,
que abre direto no navegador (inclusive localmente) e é publicado no
GitHub Pages sem servidor.
"""

from __future__ import annotations

import json
import logging
import shutil
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from string import Template
from zoneinfo import ZoneInfo

import duckdb

from pipeline.config import BANCO, PASTA_SITE

log = logging.getLogger(__name__)
MODELO = Path(__file__).parent / "modelo_painel.html"
LIMITE_PONTOS = 300  # por ano, os de maior valor
LIMITE_FORNECEDORES = 25


def _normalizar(valor):
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, (date, datetime)):
        return valor.isoformat()
    return valor


def _consultar(con: duckdb.DuckDBPyConnection, sql: str, parametros: list | None = None) -> list[dict]:
    cursor = con.execute(sql, parametros or [])
    colunas = [c[0] for c in cursor.description]
    return [{c: _normalizar(v) for c, v in zip(colunas, linha, strict=True)} for linha in cursor.fetchall()]


def montar_dados(banco: Path = BANCO, fonte: str = "camara") -> dict:
    # Sem read_only: o dbt (que roda no mesmo processo) mantém uma conexão aberta
    # com a configuração padrão, e o DuckDB exige a mesma configuração.
    with duckdb.connect(str(banco)) as con:
        anos = [linha["ano"] for linha in _consultar(con, "select ano from marts.mart_resumo_ano order by ano desc")]
        por_ano = {}
        for ano in anos:
            p = [ano]
            por_ano[str(ano)] = {
                "resumo": _consultar(con, "select * exclude (ano) from marts.mart_resumo_ano where ano = ?", p)[0],
                "mensal": _consultar(
                    con,
                    "select mes, total_reembolsado as total from marts.mart_gasto_mensal where ano = ? order by mes",
                    p,
                ),
                "categorias": _consultar(
                    con,
                    "select categoria, total_reembolsado as total, participacao from marts.mart_categorias "
                    "where ano = ? order by total desc",
                    p,
                ),
                "deputados": _consultar(
                    con,
                    "select posicao, nome, partido, uf, total_reembolsado as total, documentos "
                    "from marts.mart_deputados_ano where ano = ? order by posicao, nome",
                    p,
                ),
                "partidos": _consultar(
                    con,
                    "select partido, deputados, total_reembolsado as total, media_por_deputado as media "
                    "from marts.mart_partidos where ano = ? order by media desc",
                    p,
                ),
                "ufs": _consultar(
                    con,
                    "select uf, deputados, total_reembolsado as total, media_por_deputado as media "
                    "from marts.mart_ufs where ano = ? order by media desc",
                    p,
                ),
                "fornecedores": _consultar(
                    con,
                    "select nome, fornecedor_documento as documento, total_recebido as total, "
                    "deputados_atendidos as deputados from marts.mart_fornecedores where ano = ? "
                    f"order by total desc limit {LIMITE_FORNECEDORES}",
                    p,
                ),
                "pontos": _consultar(
                    con,
                    "select tipo, nome, partido, uf, fornecedor, valor, detalhe, url_documento as url "
                    f"from marts.mart_pontos_atencao where ano = ? order by valor desc limit {LIMITE_PONTOS}",
                    p,
                ),
            }

    return {
        "gerado_em": datetime.now(ZoneInfo("America/Sao_Paulo")).replace(microsecond=0).isoformat(),
        "fonte": fonte,
        "anos": anos,
        "dados": por_ano,
    }


def exportar(banco: Path = BANCO, pasta: Path = PASTA_SITE, fonte: str = "camara",
             docs_dbt: Path | None = None) -> Path:
    dados = montar_dados(banco, fonte)
    pasta.mkdir(parents=True, exist_ok=True)

    # "</" dentro de <script> fecharia a tag antes da hora.
    json_dados = json.dumps(dados, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    pagina = Template(MODELO.read_text(encoding="utf-8")).substitute(dados=json_dados)
    destino = pasta / "index.html"
    destino.write_text(pagina, encoding="utf-8")

    if docs_dbt and docs_dbt.exists():
        (pasta / "dbt").mkdir(exist_ok=True)
        shutil.copyfile(docs_dbt, pasta / "dbt" / "index.html")

    log.info("Painel gerado em %s (%d anos)", destino, len(dados["anos"]))
    return destino
