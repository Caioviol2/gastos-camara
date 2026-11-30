-- Empresas (CNPJ) que, no ano, receberam valor alto da cota de um único deputado.

select
    ano,
    fornecedor_documento,
    nome                as fornecedor_nome,
    total_recebido,
    documentos,
    (
        select any_value(f.deputado_id)
        from {{ ref('fct_despesas') }} as f
        where f.fornecedor_documento = m.fornecedor_documento
          and f.ano = m.ano
    )                   as deputado_id
from {{ ref('mart_fornecedores') }} as m
where fornecedor_tipo = 'CNPJ'
  and deputados_atendidos = 1
  and total_recebido >= {{ var('fornecedor_exclusivo_valor_minimo') }}
