-- Média por deputado é mais justa que o total: partidos têm bancadas de tamanhos diferentes.

select
    ano,
    partido,
    count(*)                                as deputados,
    sum(total_reembolsado)                  as total_reembolsado,
    sum(total_reembolsado) / count(*)       as media_por_deputado
from {{ ref('mart_deputados_ano') }}
group by ano, partido
