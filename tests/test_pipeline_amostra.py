"""Roda o pipeline completo (carga + dbt + painel) sobre a amostra fictícia."""

import json
import re

import duckdb
import pytest

from pipeline import carregar, exportar, transformar
from pipeline.config import PASTA_AMOSTRA


@pytest.fixture(scope="module")
def banco(tmp_path_factory):
    caminho = tmp_path_factory.mktemp("dw") / "teste.duckdb"
    carregar.carregar(sorted(PASTA_AMOSTRA.glob("Ano-*.csv")), caminho)
    transformar.transformar(caminho)  # dbt build: modelos + testes de dados
    return caminho


def consultar(banco, sql):
    with duckdb.connect(str(banco)) as con:
        return con.execute(sql).fetchall()


def test_pontos_de_atencao_plantados_sao_encontrados(banco):
    linhas = consultar(banco, "select ano, tipo, nome from marts.mart_pontos_atencao order by ano, tipo")
    esperado = []
    for ano in (2024, 2025):
        esperado += [
            (ano, "Fornecedor exclusivo", "DEPUTADO EXEMPLO 05"),
            (ano, "Nota repetida", "DEPUTADO EXEMPLO 03"),
            (ano, "Valor atípico", "DEPUTADO EXEMPLO 07"),
        ]
    assert linhas == esperado


def test_dimensao_pega_partido_mais_recente(banco):
    assert consultar(banco, "select partido_atual from marts.dim_deputado where deputado_id = 900001") == [("PB",)]


def test_liderancas_ficam_fora_dos_rankings(banco):
    assert consultar(banco, "select count(*) from marts.fct_despesas where deputado_id is null") == [(0,)]
    assert consultar(banco, "select count(*) from marts.mart_deputados_ano where nome like 'LIDERAN%'") == [(0,)]
    assert consultar(banco, "select count(*) from staging.stg_despesas where eh_lideranca") == [(10,)]


def test_categoria_sem_ponto_final(banco):
    categorias = [c for (c,) in consultar(banco, "select distinct categoria from marts.fct_despesas")]
    assert "COMBUSTÍVEIS E LUBRIFICANTES" in categorias
    assert not any(c.endswith(".") for c in categorias)


def test_glosa_reduz_o_valor_reembolsado(banco):
    linha = consultar(
        banco,
        "select valor_documento, valor_glosa, valor_liquido from marts.fct_despesas "
        "where numero_documento = 'GL-1' and ano = 2025",
    )
    assert [tuple(float(v) for v in linha[0])] == [(500.0, 120.0, 380.0)]


def test_total_bate_com_o_arquivo_bruto(banco):
    (bruto,) = consultar(
        banco,
        "select sum(cast(vlrLiquido as decimal(14,2))) from raw.despesas where nuDeputadoId <> ''",
    )[0]
    (marts,) = consultar(banco, "select sum(total_reembolsado) from marts.mart_resumo_ano")[0]
    assert bruto == marts


def test_painel_gerado(banco, tmp_path):
    destino = exportar.exportar(banco, tmp_path, fonte="amostra")
    pagina = destino.read_text(encoding="utf-8")
    assert "$dados" not in pagina
    bloco = re.search(r'<script type="application/json" id="dados">(.*?)</script>', pagina, re.S).group(1)
    dados = json.loads(bloco)
    assert dados["fonte"] == "amostra"
    assert dados["anos"] == [2025, 2024]
    ano = dados["dados"]["2025"]
    assert ano["resumo"]["deputados"] == 12
    assert len(ano["deputados"]) == 12 and ano["deputados"][0]["posicao"] == 1
    assert {p["tipo"] for p in ano["pontos"]} == {"Nota repetida", "Valor atípico", "Fornecedor exclusivo"}
