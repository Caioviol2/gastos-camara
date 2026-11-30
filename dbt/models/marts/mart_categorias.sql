select
    ano,
    categoria,
    sum(valor_liquido) as total_reembolsado,
    count(*)           as documentos,
    sum(valor_liquido) / sum(sum(valor_liquido)) over (partition by ano) as participacao
from {{ ref('fct_despesas') }}
group by ano, categoria
