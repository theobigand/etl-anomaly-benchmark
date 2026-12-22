-- the warehouse ratios must equal the Python KPI catalog, which owns the definitions
select m.kpi, m.numerator, m.denominator, k.numerator as catalog_numerator, k.denominator as catalog_denominator
from {{ ref('mart_corpus_coverage') }} m
full join (
    select * from {{ source('research', 'raw_kpi') }}
    where name in ('coverage.groups_structurally_compatible', 'coverage.groups_executable',
                   'execution.groups_executed', 'faults.clusters_outcome_exposed')
) k on k.name = m.kpi
where m.kpi is null or k.name is null
   or m.numerator <> k.numerator or m.denominator <> k.denominator
