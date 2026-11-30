-- O fato não pode perder nem inventar dinheiro: o total precisa bater com o
-- staging (sem lideranças). Retorna linha = teste falha.

with staging as (
    select sum(valor_liquido) as total
    from {{ ref('stg_despesas') }}
    where not eh_lideranca and deputado_id is not null
),
fato as (
    select sum(valor_liquido) as total from {{ ref('fct_despesas') }}
)
select staging.total as total_staging, fato.total as total_fato
from staging, fato
where abs(coalesce(staging.total, 0) - coalesce(fato.total, 0)) > 0.01
