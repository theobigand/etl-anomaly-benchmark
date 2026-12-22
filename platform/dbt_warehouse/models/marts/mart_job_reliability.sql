-- one row per batch; every rate keeps its numerator and denominator
select batch,
       count(*) as jobs,
       count(*) filter (where succeeded) as jobs_succeeded,
       count(*) filter (where attempts > 1) as jobs_retried,
       sum(attempts) as attempts,
       sum(deferrals) as deferrals,
       count(*) filter (where succeeded) / count(*) as success_rate,
       count(*) filter (where attempts > 1) / count(*) as retry_rate,
       'project_operational' as evidence_class
from {{ ref('int_job') }}
group by batch
