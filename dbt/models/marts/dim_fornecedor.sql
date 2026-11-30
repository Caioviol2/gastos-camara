-- Dimensão de fornecedores identificados por CNPJ/CPF. O nome escolhido é o
-- mais usado nas notas (o mesmo CNPJ aparece escrito de vários jeitos).

with nomes as (

    select
        fornecedor_documento,
        fornecedor_tipo,
        fornecedor_nome,
        count(*) as vezes
    from {{ ref('fct_despesas') }}
    where fornecedor_documento is not null
    group by all

)

select
    fornecedor_documento,
    fornecedor_tipo,
    fornecedor_nome as nome
from nomes
qualify row_number() over (
    partition by fornecedor_documento
    order by vezes desc, fornecedor_nome
) = 1
