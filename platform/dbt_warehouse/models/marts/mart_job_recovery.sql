-- a job that failed and later succeeded, from recorded events: how long recovery took
with failed as (
    select batch, job_id, min(ts) as failed_at from {{ ref('stg_job_event') }}
    where event = 'stage.failed' and job_id is not null group by batch, job_id
)
select f.batch, f.job_id, f.failed_at, min(e.ts) as recovered_at,
       date_diff('millisecond', f.failed_at, min(e.ts)) / 1000.0 as seconds_to_recover,
       'project_operational' as evidence_class
from failed f
join {{ ref('stg_job_event') }} e
  on e.batch = f.batch and e.job_id = f.job_id and e.event = 'stage.completed' and e.ts >= f.failed_at
group by f.batch, f.job_id, f.failed_at
