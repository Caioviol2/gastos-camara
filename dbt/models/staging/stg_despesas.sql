-- Camada staging: uma linha por linha do arquivo, com nomes em português,
-- tipos corretos e textos limpos. Nenhuma regra de negócio aqui.

with fonte as (

    select * from {{ source('camara', 'despesas') }}

),

tipado as (

    select
        arquivo || '#' || linha                                              as id_despesa,
        try_cast(nullif(trim(nuDeputadoId), '') as integer)                  as deputado_id,
        trim(txNomeParlamentar)                                              as nome_parlamentar,
        nullif(trim(sgUF), '')                                               as uf,
        nullif(trim(sgPartido), '')                                          as partido,

        -- A Câmara às vezes termina a categoria com ponto ("COMBUSTÍVEIS E LUBRIFICANTES.")
        regexp_replace(trim(txtDescricao), '[\s.]+$', '')                    as categoria,
        nullif(regexp_replace(trim(txtDescricaoEspecificacao), '[\s.]+$', ''), '') as subcategoria,

        nullif(trim(txtFornecedor), '')                                      as fornecedor_nome,
        nullif(regexp_replace(txtCNPJCPF, '[^0-9]', '', 'g'), '')            as fornecedor_documento,
        nullif(trim(txtNumero), '')                                          as numero_documento,
        try_cast(indTipoDocumento as integer)                                as tipo_documento,
        nullif(trim(txtTrecho), '')                                          as trecho,

        try_cast(left(datEmissao, 10) as date)                               as data_emissao,
        coalesce(try_cast(vlrDocumento as decimal(14, 2)), 0)                as valor_documento,
        coalesce(try_cast(vlrGlosa as decimal(14, 2)), 0)                    as valor_glosa,
        coalesce(try_cast(vlrLiquido as decimal(14, 2)), 0)                  as valor_liquido,

        try_cast(numAno as integer)                                          as ano,
        try_cast(numMes as integer)                                          as mes,
        coalesce(try_cast(numParcela as integer), 0)                         as parcela,

        nullif(trim(ideDocumento), '')                                       as documento_id,
        nullif(trim(urlDocumento), '')                                       as url_documento,

        -- Lideranças partidárias também usam a cota, mas não são deputados:
        -- vêm sem UF e sem CPF.
        (nullif(trim(sgUF), '') is null and nullif(trim(cpf), '') is null)   as eh_lideranca

    from fonte

)

select
    *,
    case length(fornecedor_documento)
        when 14 then 'CNPJ'
        when 11 then 'CPF'
        else 'NAO_INFORMADO'
    end as fornecedor_tipo
from tipado
where ano is not null
