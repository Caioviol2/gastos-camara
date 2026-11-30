-- O total do resumo anual precisa ser igual à soma do ranking de deputados.
with resumo as (
    select ano, total_reembolsado from {{ ref('mart_resumo_ano') }}
),
ranking as (
    select ano, sum(total_reembolsado) as total from {{ ref('mart_deputados_ano') }} group by ano
)
select resumo.ano, resumo.total_reembolsado, ranking.total
from resumo
join ranking using (ano)
where abs(resumo.total_reembolsado - ranking.total) > 0.01
