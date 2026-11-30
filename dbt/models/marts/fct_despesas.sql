-- Fato: uma linha por despesa de deputado (lideranças ficam de fora).

select
    id_despesa,
    deputado_id,
    ano,
    mes,
    data_emissao,
    categoria,
    subcategoria,
    fornecedor_documento,
    fornecedor_nome,
    fornecedor_tipo,
    numero_documento,
    parcela,
    trecho,
    partido      as partido_na_data,
    uf,
    valor_documento,
    valor_glosa,
    valor_liquido,
    url_documento
from {{ ref('stg_despesas') }}
where not eh_lideranca
  and deputado_id is not null
