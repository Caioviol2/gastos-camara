select
    ano,
    mes,
    sum(valor_liquido) as total_reembolsado,
    count(*)           as documentos
from {{ ref('fct_despesas') }}
group by ano, mes
