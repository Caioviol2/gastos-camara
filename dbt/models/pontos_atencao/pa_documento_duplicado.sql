-- Mesma nota (fornecedor + número + valor) lançada mais de uma vez pelo mesmo deputado.
-- Parcelas são excluídas, porque nelas a repetição é esperada.

select
    ano,
    deputado_id,
    fornecedor_documento,
    any_value(fornecedor_nome)           as fornecedor_nome,
    numero_documento,
    valor_documento,
    count(*)                             as lancamentos,
    sum(valor_liquido)                   as valor_total,
    min(url_documento)                   as url_documento
from {{ ref('fct_despesas') }}
where parcela = 0
  and valor_documento > 0
  and fornecedor_documento is not null
  and numero_documento is not null
  and upper(numero_documento) not in ('0', 'S/N', 'SN', 'SEM NUMERO')
group by ano, deputado_id, fornecedor_documento, numero_documento, valor_documento
having count(*) > 1
