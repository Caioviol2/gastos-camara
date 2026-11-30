"""Caminhos e constantes usados por todas as etapas do pipeline."""

from __future__ import annotations

from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent

PASTA_RAW = RAIZ / "data" / "raw"  # CSVs baixados da Câmara (não vão para o Git)
BANCO = RAIZ / "data" / "warehouse.duckdb"  # data warehouse local
PASTA_DBT = RAIZ / "dbt"
PASTA_AMOSTRA = RAIZ / "amostra"  # dados fictícios para testes e desenvolvimento
PASTA_SITE = RAIZ / "site"  # painel gerado (publicado no GitHub Pages)

URL_COTA = "https://www.camara.leg.br/cotas/Ano-{ano}.csv.zip"

# Colunas que o pipeline usa. Se a Câmara mudar o layout, a carga para aqui
# com uma mensagem clara, em vez de gerar números errados lá na frente.
COLUNAS_OBRIGATORIAS = [
    "txNomeParlamentar",
    "cpf",
    "sgUF",
    "sgPartido",
    "txtDescricao",
    "txtDescricaoEspecificacao",
    "txtFornecedor",
    "txtCNPJCPF",
    "txtNumero",
    "indTipoDocumento",
    "datEmissao",
    "vlrDocumento",
    "vlrGlosa",
    "vlrLiquido",
    "numMes",
    "numAno",
    "numParcela",
    "txtTrecho",
    "nuDeputadoId",
    "ideDocumento",
    "urlDocumento",
]


def anos_padrao(quantidade: int = 3) -> list[int]:
    """Os últimos `quantidade` anos, incluindo o atual (ex.: 2024, 2025, 2026)."""
    atual = date.today().year
    return list(range(atual - quantidade + 1, atual + 1))
