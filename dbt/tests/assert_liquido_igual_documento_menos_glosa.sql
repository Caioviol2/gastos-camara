-- Regra da Câmara: valor líquido = valor do documento - glosa.
-- Fica como AVISO (warn): há exceções legítimas, como compensação de bilhetes.
{{ config(severity='warn') }}

select id_despesa, valor_documento, valor_glosa, valor_liquido
from {{ ref('stg_despesas') }}
where abs(valor_documento - valor_glosa - valor_liquido) > 0.01
