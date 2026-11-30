select
    f.ano,
    f.fornecedor_documento,
    forn.nome,
    forn.fornecedor_tipo,
    sum(f.valor_liquido)              as total_recebido,
    count(distinct f.deputado_id)     as deputados_atendidos,
    count(*)                          as documentos
from {{ ref('fct_despesas') }} as f
inner join {{ ref('dim_fornecedor') }} as forn using (fornecedor_documento)
group by all
