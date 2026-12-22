-- the same ratios as the Python KPI catalog, which owns their definitions (tests/assert_kpi_parity)
with acquired as (
    select count(*) as n, count(distinct cluster) as clusters
    from {{ source('research', 'raw_group_stage') }} where stage = 'acquired' and reached
),
totals as (
    select count(distinct cluster) as clusters,
           count(distinct cluster) filter (where cluster_outcome_exposed) as exposed
    from {{ source('research', 'raw_group_stage') }}
)
select case stage when 'structurally_compatible' then 'coverage.groups_structurally_compatible'
                  when 'executable' then 'coverage.groups_executable'
                  when 'executed' then 'execution.groups_executed'
                  else stage end as kpi,
       count(*) filter (where reached) as numerator, any_value(acquired.n) as denominator
from {{ source('research', 'raw_group_stage') }} cross join acquired
where stage <> 'acquired'
group by stage
union all
select 'faults.clusters_outcome_exposed', exposed, clusters from totals
