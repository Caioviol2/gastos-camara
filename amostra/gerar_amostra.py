"""Gera arquivos de AMOSTRA no mesmo formato da Câmara, com dados fictícios.

Servem para os testes automatizados e para desenvolver sem baixar os
arquivos reais (que têm dezenas de MB). Nomes, partidos e fornecedores
são inventados ("Deputado Exemplo 01", "PA", "Fornecedor Exemplo").

Pontos de atenção plantados de propósito, para os testes conferirem:
- Deputado Exemplo 03: a mesma nota lançada duas vezes (duplicidade);
- Deputado Exemplo 07: uma refeição de R$ 60.000 (valor atípico);
- Deputado Exemplo 05: fornecedor que só atende ele, com mais de R$ 30 mil.

Uso: python amostra/gerar_amostra.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

PASTA = Path(__file__).parent

COLUNAS = [
    "txNomeParlamentar", "cpf", "ideCadastro", "nuCarteiraParlamentar", "nuLegislatura", "sgUF",
    "sgPartido", "codLegislatura", "numSubCota", "txtDescricao", "numEspecificacaoSubCota",
    "txtDescricaoEspecificacao", "txtFornecedor", "txtCNPJCPF", "txtNumero", "indTipoDocumento",
    "datEmissao", "vlrDocumento", "vlrGlosa", "vlrLiquido", "numMes", "numAno", "numParcela",
    "txtPassageiro", "txtTrecho", "numLote", "numRessarcimento", "datPagamentoRestituicao",
    "vlrRestituicao", "nuDeputadoId", "ideDocumento", "urlDocumento",
]

# (categoria, valor típico mínimo, máximo) — nomes iguais aos da Câmara, com o ponto final que ela usa
CATEGORIAS = [
    ("MANUTENÇÃO DE ESCRITÓRIO DE APOIO À ATIVIDADE PARLAMENTAR", 800, 6000),
    ("DIVULGAÇÃO DA ATIVIDADE PARLAMENTAR.", 1500, 15000),
    ("COMBUSTÍVEIS E LUBRIFICANTES.", 100, 600),
    ("PASSAGEM AÉREA - SIGEPA", 400, 2500),
    ("TELEFONIA", 50, 400),
    ("FORNECIMENTO DE ALIMENTAÇÃO DO PARLAMENTAR", 30, 250),
    ("LOCAÇÃO OU FRETAMENTO DE VEÍCULOS AUTOMOTORES", 2000, 9000),
    ("HOSPEDAGEM ,EXCETO DO PARLAMENTAR NO DISTRITO FEDERAL.", 200, 1200),
]

PARTIDOS = ["PA", "PB", "PC", "PD"]
UFS = ["SP", "RJ", "MG", "BA", "RS", "PE"]


def _cnpj(n: int) -> str:
    base = f"{n:08d}0001{n % 97:02d}"
    return f"{base[:2]}.{base[2:5]}.{base[5:8]}/{base[8:12]}-{base[12:14]}"


FORNECEDORES = [(f"FORNECEDOR EXEMPLO {i:02d} LTDA", _cnpj(10_000_000 + i)) for i in range(1, 31)]


def _linha(dep: dict, categoria: str, fornecedor: tuple[str, str], numero: str, data: date,
           valor: float, ide: int, parcela: int = 0, glosa: float = 0.0) -> dict:
    return {
        "txNomeParlamentar": dep["nome"],
        "cpf": dep["cpf"],
        "ideCadastro": str(dep["id"]),
        "nuCarteiraParlamentar": str(dep["id"] % 1000),
        "nuLegislatura": "2023",
        "sgUF": dep["uf"],
        "sgPartido": dep["partido"],
        "codLegislatura": "57",
        "numSubCota": "1",
        "txtDescricao": categoria,
        "numEspecificacaoSubCota": "0",
        "txtDescricaoEspecificacao": "",
        "txtFornecedor": fornecedor[0],
        "txtCNPJCPF": fornecedor[1],
        "txtNumero": numero,
        "indTipoDocumento": "0",
        "datEmissao": f"{data.isoformat()}T00:00:00",
        "vlrDocumento": f"{valor:.2f}",
        "vlrGlosa": f"{glosa:.2f}",
        "vlrLiquido": f"{valor - glosa:.2f}",
        "numMes": str(data.month),
        "numAno": str(data.year),
        "numParcela": str(parcela),
        "txtPassageiro": dep["nome"] if "PASSAGEM" in categoria else "",
        "txtTrecho": "BSB/GRU" if "PASSAGEM" in categoria else "",
        "numLote": str(ide // 10),
        "numRessarcimento": "",
        "datPagamentoRestituicao": "",
        "vlrRestituicao": "",
        "nuDeputadoId": str(dep["id"]),
        "ideDocumento": str(ide),
        "urlDocumento": f"https://www.camara.leg.br/cota-parlamentar/documentos/exemplo/{ide}.pdf",
    }


def gerar(ano: int, linhas_por_deputado: int = 120) -> list[dict]:
    aleatorio = random.Random(ano)  # semente fixa: o arquivo sai sempre igual
    deputados = [
        {
            "id": 900000 + i,
            "nome": f"DEPUTADO EXEMPLO {i:02d}",
            "cpf": f"{i:011d}",
            "uf": UFS[i % len(UFS)],
            "partido": PARTIDOS[i % len(PARTIDOS)],
        }
        for i in range(1, 13)
    ]
    # Um deputado troca de partido no meio do ano (a dimensão deve pegar o mais recente).
    troca = deputados[0]

    linhas: list[dict] = []
    ide = ano * 100000
    inicio = date(ano, 1, 1)
    for dep in deputados:
        for _ in range(linhas_por_deputado):
            categoria, minimo, maximo = aleatorio.choice(CATEGORIAS)
            fornecedor = aleatorio.choice(FORNECEDORES)
            data = inicio + timedelta(days=aleatorio.randint(0, 330))
            valor = round(aleatorio.uniform(minimo, maximo), 2)
            ide += 1
            linha = _linha(dep, categoria, fornecedor, str(aleatorio.randint(1000, 999999)), data, valor, ide)
            if dep is troca and data.month >= 7:
                linha["sgPartido"] = "PB"
            linhas.append(linha)

    # Ponto de atenção 1: mesma nota duas vezes
    dep3 = deputados[2]
    for _ in range(2):
        ide += 1
        linhas.append(_linha(dep3, CATEGORIAS[0][0], FORNECEDORES[4], "NF-7781", date(ano, 3, 10), 4200.0, ide))

    # Ponto de atenção 2: valor muito acima do comum na categoria
    ide += 1
    linhas.append(_linha(deputados[6], CATEGORIAS[5][0], FORNECEDORES[8], "88112", date(ano, 5, 20), 60000.0, ide))

    # Ponto de atenção 3: fornecedor exclusivo de um deputado, com valor alto
    exclusivo = ("CONSULTORIA EXEMPLO EXCLUSIVA LTDA", _cnpj(77_777_777))
    for mes in range(1, 9):
        ide += 1
        linhas.append(_linha(deputados[4], CATEGORIAS[1][0], exclusivo, f"EX-{mes}", date(ano, mes, 15), 9000.0, ide))

    # Glosa: a Câmara não reembolsou parte de uma nota
    ide += 1
    linhas.append(
        _linha(deputados[1], CATEGORIAS[2][0], FORNECEDORES[2], "GL-1", date(ano, 2, 2), 500.0, ide, glosa=120.0)
    )

    # Liderança partidária (não é deputado: sem UF e sem CPF) — fica fora dos rankings
    lideranca = {"id": 0, "nome": "LIDERANÇA DO PA", "cpf": "", "uf": "", "partido": ""}
    for i in range(5):
        ide += 1
        linha = _linha(lideranca, CATEGORIAS[1][0], FORNECEDORES[i], f"LID-{i}", date(ano, 4, 1 + i), 3000.0, ide)
        linha["nuDeputadoId"] = ""
        linhas.append(linha)

    return linhas


def salvar(ano: int, pasta: Path = PASTA) -> Path:
    destino = pasta / f"Ano-{ano}.csv"
    # Mesmo formato da Câmara: UTF-8 com BOM, separador ";", tudo entre aspas.
    with destino.open("w", encoding="utf-8-sig", newline="") as arquivo:
        escritor = csv.DictWriter(arquivo, fieldnames=COLUNAS, delimiter=";", quoting=csv.QUOTE_ALL)
        escritor.writeheader()
        escritor.writerows(gerar(ano))
    return destino


if __name__ == "__main__":
    for ano in (2024, 2025):
        print(salvar(ano))
