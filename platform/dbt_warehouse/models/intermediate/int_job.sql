-- one row per job of a batch: what its attempts add up to
select batch, job_id,
       count(*) filter (where not not_run) as attempts,
       count(*) filter (where status = 'deferred') as deferrals,
       bool_or(succeeded) as succeeded,
       arg_max(failure_class, line_no) filter (where failure_class is not null) as last_failure_class
from {{ ref('stg_job_attempt') }}
group by batch, job_id
