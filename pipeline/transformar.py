"""Etapa 3: roda o dbt (modelos + testes) e gera a documentação do dbt."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from pipeline.config import BANCO, PASTA_DBT

log = logging.getLogger(__name__)


class FalhaNoDbt(RuntimeError):
    pass


def _rodar_dbt(argumentos: list[str], banco: Path) -> None:
    # Import aqui para o resto do pipeline funcionar mesmo sem o dbt instalado.
    from dbt.cli.main import dbtRunner

    os.environ["GASTOS_BANCO"] = str(Path(banco).resolve())
    comando = [*argumentos, "--project-dir", str(PASTA_DBT), "--profiles-dir", str(PASTA_DBT)]
    log.info("dbt %s", " ".join(argumentos))
    resultado = dbtRunner().invoke(comando)
    if not resultado.success:
        raise FalhaNoDbt(f"dbt {' '.join(argumentos)} falhou: {resultado.exception or 'veja o log acima'}")


def transformar(banco: Path = BANCO) -> None:
    """`dbt build` cria todos os modelos e roda todos os testes, na ordem certa."""
    _rodar_dbt(["build"], banco)


def gerar_documentacao(banco: Path = BANCO) -> Path:
    """Gera o site de documentação do dbt em um único HTML."""
    _rodar_dbt(["docs", "generate", "--static"], banco)
    return PASTA_DBT / "target" / "static_index.html"
