"""Linha de comando do pipeline.

    python -m pipeline executar                 tudo: baixar → carregar → dbt → painel
    python -m pipeline executar --amostra       o mesmo, com os dados fictícios de amostra/
    python -m pipeline executar --anos 2025     só os anos escolhidos
    python -m pipeline baixar | carregar | transformar | exportar   uma etapa por vez
"""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from pipeline import baixar, carregar, exportar, transformar
from pipeline.config import BANCO, PASTA_AMOSTRA, PASTA_RAW, anos_padrao

log = logging.getLogger("pipeline")


def _arquivos(args: argparse.Namespace) -> list[Path]:
    pasta = PASTA_AMOSTRA if args.amostra else PASTA_RAW
    arquivos = sorted(pasta.glob("Ano-*.csv"))
    if args.anos:
        arquivos = [a for a in arquivos if int(a.stem.split("-")[1]) in args.anos]
    if not arquivos:
        raise SystemExit(f"Nenhum arquivo Ano-*.csv em {pasta}. Rode primeiro: python -m pipeline baixar")
    return arquivos


def etapa_baixar(args):
    baixar.baixar(args.anos or anos_padrao())


def etapa_carregar(args):
    carregar.carregar(_arquivos(args), BANCO)


def etapa_transformar(args):
    transformar.transformar(BANCO)


def etapa_exportar(args):
    docs = None if args.sem_docs else transformar.gerar_documentacao(BANCO)
    exportar.exportar(BANCO, fonte="amostra" if args.amostra else "camara", docs_dbt=docs)


def executar(args):
    if not args.amostra:
        etapa_baixar(args)
    etapa_carregar(args)
    etapa_transformar(args)
    etapa_exportar(args)
    log.info("Pronto! Abra site/index.html no navegador.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="pipeline", description="Pipeline de gastos da Cota Parlamentar")
    comum = argparse.ArgumentParser(add_help=False)
    comum.add_argument("--anos", type=int, nargs="+", help="anos a processar (padrão: os 3 últimos)")
    comum.add_argument("--amostra", action="store_true", help="usa os dados fictícios de amostra/")
    comum.add_argument("--sem-docs", action="store_true", help="não gera a documentação do dbt")

    sub = parser.add_subparsers(dest="comando", required=True)
    for nome, funcao, ajuda in [
        ("executar", executar, "roda todas as etapas"),
        ("baixar", etapa_baixar, "baixa os arquivos da Câmara"),
        ("carregar", etapa_carregar, "carrega os CSVs no DuckDB"),
        ("transformar", etapa_transformar, "roda os modelos e testes do dbt"),
        ("exportar", etapa_exportar, "gera o painel HTML"),
    ]:
        sub.add_parser(nome, parents=[comum], help=ajuda).set_defaults(func=funcao)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    try:
        args.func(args)
    except (transformar.FalhaNoDbt, carregar.LayoutInesperado, RuntimeError) as erro:
        log.error("%s", erro)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
