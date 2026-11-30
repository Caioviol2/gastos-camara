select
    ano,
    sum(valor_liquido)                                  as total_reembolsado,
    count(distinct deputado_id)                         as deputados,
    count(*)                                            as documentos,
    count(distinct fornecedor_documento)                as fornecedores,
    sum(valor_liquido) / count(distinct deputado_id)    as media_por_deputado,
    max(data_emissao)                                   as ultima_despesa
from {{ ref('fct_despesas') }}
group by ano
