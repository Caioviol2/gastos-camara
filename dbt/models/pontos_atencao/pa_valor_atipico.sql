-- Lançamentos muito acima do padrão da própria categoria: acima do quantil
-- configurado E mais de N vezes a mediana. Comparar dentro da categoria
-- evita marcar aluguel de escritório só por ser mais caro que um café.
-- As estatísticas são calculadas por ano, porque os preços mudam com o tempo.

with estatisticas as (

    select
        ano,
        categoria,
        quantile_cont(valor_liquido, 0.5)                                       as mediana,
        quantile_cont(valor_liquido, {{ var('valor_atipico_quantil') }})        as limite_quantil,
        count(*)                                                                as lancamentos
    from {{ ref('fct_despesas') }}
    where valor_liquido > 0
    group by ano, categoria
    having count(*) >= {{ var('valor_atipico_minimo_lancamentos') }}

)

select
    f.id_despesa,
    f.ano,
    f.deputado_id,
    f.categoria,
    f.fornecedor_nome,
    f.valor_liquido,
    e.mediana                                   as mediana_categoria,
    f.valor_liquido / nullif(e.mediana, 0)      as vezes_a_mediana,
    f.url_documento
from {{ ref('fct_despesas') }} as f
inner join estatisticas as e using (ano, categoria)
where f.valor_liquido > e.limite_quantil
  and f.valor_liquido > e.mediana * {{ var('valor_atipico_multiplo_mediana') }}
