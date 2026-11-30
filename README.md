# Gastos da Cota Parlamentar

[![Testes](https://github.com/Caioviol2/gastos-camara/actions/workflows/testes.yml/badge.svg)](https://github.com/Caioviol2/gastos-camara/actions/workflows/testes.yml)
[![Pipeline](https://github.com/Caioviol2/gastos-camara/actions/workflows/pipeline.yml/badge.svg)](https://github.com/Caioviol2/gastos-camara/actions/workflows/pipeline.yml)

Pipeline de dados de ponta a ponta sobre os gastos dos deputados federais com a **Cota para o Exercício da Atividade Parlamentar (CEAP)**. Ele usa os dados abertos da Câmara dos Deputados e segue o fluxo **ingestão em Python → data warehouse em DuckDB → modelagem e testes com dbt → painel publicado no GitHub Pages**.

Roda sozinho toda semana, sem servidor e sem custo.

- **Painel:** https://caioviol2.github.io/gastos-camara/
- **Documentação dos dados (dbt docs):** https://caioviol2.github.io/gastos-camara/dbt/

## O que o painel mostra

- Total reembolsado, deputados, média por deputado e número de notas, por ano.
- Gasto por mês, por categoria, por partido e por UF (média por deputado).
- Ranking de deputados com busca.
- Fornecedores que mais receberam.
- **Pontos de atenção** encontrados automaticamente:
  - nota lançada duas vezes;
  - valor muito acima do padrão da categoria;
  - empresa que recebeu valor alto de um único deputado.

  São sinais estatísticos para conferir no documento original, **não acusações**.

## Arquitetura

```mermaid
flowchart LR
    A[Câmara dos Deputados<br/>Ano-AAAA.csv.zip] -->|pipeline/baixar.py| B[data/raw/*.csv]
    B -->|pipeline/carregar.py| C[(DuckDB<br/>raw.despesas)]
    C -->|dbt| D[staging<br/>stg_despesas]
    D --> E[marts<br/>fct + dims + agregados]
    D --> F[pontos_atencao]
    E & F -->|pipeline/exportar.py| G[Painel HTML]
    G --> H[GitHub Pages]
    I[GitHub Actions<br/>toda segunda] -.-> A
```

### Camadas do dbt

| Camada | Modelos | O que faz |
|---|---|---|
| **raw** | `raw.despesas` | O arquivo da Câmara como veio, tudo em texto |
| **staging** | `stg_despesas` | Tipos, nomes em português, limpeza de texto, marca lideranças |
| **marts** | `fct_despesas`, `dim_deputado`, `dim_fornecedor` | Modelo dimensional (fato + dimensões) |
| **marts** | `mart_resumo_ano`, `mart_gasto_mensal`, `mart_categorias`, `mart_deputados_ano`, `mart_partidos`, `mart_ufs`, `mart_fornecedores` | Agregados prontos para o painel |
| **pontos_atencao** | `pa_documento_duplicado`, `pa_valor_atipico`, `pa_fornecedor_exclusivo`, `mart_pontos_atencao` | Detecção de anomalias em SQL |

**38 testes de dados** rodam a cada execução. Eles cobrem:
- unicidade e não nulos;
- integridade referencial entre fato e dimensão;
- valores aceitos;
- regras de negócio próprias, como "o total do fato bate com o staging" e "valor líquido = documento − glosa".

Se um teste falhar, o painel não é publicado com dados errados.

## Como rodar

```bash
git clone https://github.com/Caioviol2/gastos-camara.git
cd gastos-camara
python -m venv .venv
.venv\Scripts\activate          # Windows (Linux/Mac: source .venv/bin/activate)
pip install -r requirements-dev.txt

# Teste rápido com dados FICTÍCIOS (segundos, sem internet)
python -m pipeline executar --amostra

# Dados reais da Câmara (baixa ~3 anos, alguns minutos)
python -m pipeline executar

# Só um ano
python -m pipeline executar --anos 2025
```

Depois abra `site/index.html` no navegador.

Também dá para rodar uma etapa por vez (`baixar`, `carregar`, `transformar`, `exportar`), ou consultar o banco direto:

```bash
python -c "import duckdb; print(duckdb.connect('data/warehouse.duckdb').sql('select * from marts.mart_partidos order by ano desc, media_por_deputado desc limit 10'))"
```

Testes automatizados (incluem um `dbt build` completo sobre a amostra):

```bash
pytest
```

## Estrutura

```
gastos-camara/
├── pipeline/                 # Python: baixar, carregar, transformar (dbt), exportar
│   └── modelo_painel.html    # modelo do painel
├── dbt/
│   ├── models/staging/       # limpeza e tipagem
│   ├── models/marts/         # fato, dimensões e agregados
│   ├── models/pontos_atencao/# anomalias
│   └── tests/                # testes de regra de negócio
├── amostra/                  # dados FICTÍCIOS no formato da Câmara (testes)
├── tests/                    # pytest
├── docs/DOCUMENTACAO.md      # documentação completa
└── .github/workflows/        # pipeline semanal + CI
```

## Decisões de projeto

- **DuckDB:** é um banco analítico que roda num arquivo, sem servidor. Lê o CSV direto e processa centenas de milhares de linhas em segundos.
- **Tudo como texto na carga:** a conversão de tipos fica no dbt, onde é testada. Um valor estranho no arquivo não derruba a ingestão.
- **Validação do layout:** se a Câmara mudar as colunas do arquivo, a carga para com uma mensagem clara, em vez de gerar números errados.
- **Valor líquido:** todos os totais usam `vlrLiquido`, o valor efetivamente reembolsado (documento menos glosa).
- **Partido por ano:** o ranking usa o partido da última despesa de cada deputado no ano, porque deputados trocam de partido.
- **Lideranças partidárias** também usam a cota, mas não são deputados. Ficam no staging, marcadas, e fora dos rankings.
- **Amostra fictícia com anomalias plantadas:** os testes conferem que cada uma delas é encontrada.

## Tecnologias

Python 3.12 · DuckDB · dbt (dbt-duckdb) · pytest · Ruff · GitHub Actions · GitHub Pages · Chart.js

## Fonte e licença

Os dados são da [Câmara dos Deputados — Dados Abertos](https://dadosabertos.camara.leg.br), arquivos anuais da CEAP. O código está sob a licença MIT.
