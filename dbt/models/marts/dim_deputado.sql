-- Dimensão de deputados: uma linha por deputado, com o partido e a UF
-- mais recentes (deputados trocam de partido ao longo do mandato).

select
    deputado_id,
    nome_parlamentar as nome,
    partido          as partido_atual,
    uf
from {{ ref('stg_despesas') }}
where not eh_lideranca
  and deputado_id is not null
qualify row_number() over (
    partition by deputado_id
    order by data_emissao desc nulls last, id_despesa desc
) = 1
