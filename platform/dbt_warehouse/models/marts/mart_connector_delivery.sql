-- what each connector delivered and held back, per source batch (synthetic)
select
    batch,
    connector,
    count(*) as runs,
    sum(delivered)::bigint as delivered,
    sum(loaded)::bigint as loaded,
    sum(quarantined)::bigint as quarantined,
    sum(duplicates)::bigint as duplicates,
    sum(deferred)::bigint as deferred,
    sum(refused)::bigint as refused,
    sum(late)::bigint as late,
    sum(retries)::bigint as retries,
    'synthetic operational scenario' as evidence_class
from {{ source('scenario', 'raw_connector_run') }}
group by 1, 2
