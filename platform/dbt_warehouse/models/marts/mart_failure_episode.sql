-- failed attempts of a batch by class: how many, of how many, and whether a later attempt succeeded
with attempts as (
    select batch, count(*) as batch_attempts from {{ ref('stg_job_attempt') }}
    where not not_run group by batch
)
select a.batch, a.failure_class,
       count(*) as failed_attempts, any_value(t.batch_attempts) as batch_attempts,
       count(distinct a.job_id) as jobs_affected,
       count(distinct a.job_id) filter (where j.succeeded) as jobs_recovered,
       'project_operational' as evidence_class
from {{ ref('stg_job_attempt') }} a
join attempts t using (batch)
join {{ ref('int_job') }} j using (batch, job_id)
where a.failure_class is not null
group by a.batch, a.failure_class
