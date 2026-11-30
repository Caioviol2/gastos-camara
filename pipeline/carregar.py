"""Etapa 2: carrega os CSVs brutos no DuckDB (tabela raw.despesas).

Tudo entra como texto (all_varchar). A conversão de tipos fica no dbt
(camada staging), onde é testada e documentada. Assim, um valor estranho
no arquivo nunca derruba a carga.
"""

from __future__ import annotations

import logging
from pathlib import Path

import duckdb

from pipeline.config import BANCO, COLUNAS_OBRIGATORIAS

log = logging.getLogger(__name__)


class LayoutInesperado(RuntimeError):
    pass


def carregar(arquivos: list[Path], banco: Path = BANCO) -> int:
    if not arquivos:
        raise ValueError("Nenhum arquivo para carregar.")
    banco.parent.mkdir(parents=True, exist_ok=True)

    caminhos = [str(Path(a).resolve()).replace("\\", "/") for a in arquivos]
    with duckdb.connect(str(banco)) as con:
        con.execute("create schema if not exists raw")
        con.execute(
            """
            create or replace table raw.despesas as
            select
                *,
                regexp_extract(filename, '[^/\\\\]+$') as arquivo,
                row_number() over (partition by filename) as linha
            from read_csv(
                ?,
                delim = ';',
                header = true,
                quote = '"',
                all_varchar = true,
                filename = true,
                union_by_name = true
            )
            """,
            [caminhos],
        )

        colunas = {linha[0] for linha in con.execute("describe raw.despesas").fetchall()}
        faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in colunas]
        if faltando:
            raise LayoutInesperado(f"Colunas ausentes no arquivo da Câmara: {', '.join(faltando)}")

        total = con.execute("select count(*) from raw.despesas").fetchone()[0]

    log.info("Carregadas %s linhas de %d arquivo(s) em raw.despesas", f"{total:,}".replace(",", "."), len(arquivos))
    return total
