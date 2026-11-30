-- Cada deputado aparece no máximo uma vez por ano no ranking.
select ano, deputado_id, count(*) as vezes
from {{ ref('mart_deputados_ano') }}
group by ano, deputado_id
having count(*) > 1
