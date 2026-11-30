-- Junta os três tipos de ponto de atenção num formato único para o painel.
-- São sinais estatísticos para olhar com cuidado, NÃO indicam irregularidade.

with todos as (

    select
        ano,
        'Nota repetida'                                         as tipo,
        deputado_id,
        fornecedor_nome                                         as fornecedor,
        valor_total                                             as valor,
        lancamentos || ' lançamentos da nota ' || numero_documento
            || ' com o mesmo valor'                             as detalhe,
        url_documento
    from {{ ref('pa_documento_duplicado') }}

    union all

    select
        ano,
        'Valor atípico',
        deputado_id,
        fornecedor_nome,
        valor_liquido,
        round(vezes_a_mediana, 0)::integer || 'x a mediana da categoria '
            || lower(categoria),
        url_documento
    from {{ ref('pa_valor_atipico') }}

    union all

    select
        ano,
        'Fornecedor exclusivo',
        deputado_id,
        fornecedor_nome,
        total_recebido,
        'Empresa recebeu só deste deputado no ano (' || documentos || ' notas)',
        null
    from {{ ref('pa_fornecedor_exclusivo') }}

)

select
    t.*,
    d.nome,
    d.partido_atual as partido,
    d.uf
from todos as t
left join {{ ref('dim_deputado') }} as d using (deputado_id)
