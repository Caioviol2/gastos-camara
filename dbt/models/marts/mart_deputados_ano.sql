-- Gasto de cada deputado em cada ano. O partido é o da última despesa do ano.

with por_deputado as (

    select
        f.ano,
        f.deputado_id,
        d.nome,
        arg_max(f.partido_na_data, f.data_emissao) as partido,
        arg_max(f.uf, f.data_emissao)              as uf,
        sum(f.valor_liquido)                       as total_reembolsado,
        count(*)                                   as documentos,
        count(distinct f.mes)                      as meses_com_despesa
    from {{ ref('fct_despesas') }} as f
    inner join {{ ref('dim_deputado') }} as d using (deputado_id)
    group by all

)

select
    *,
    rank() over (partition by ano order by total_reembolsado desc) as posicao
from por_deputado
