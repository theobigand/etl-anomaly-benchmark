-- seconds from the start of an attempt to its seal; only batches that recorded events have any
select batch, job_id, attempt,
       min(ts) filter (where event = 'stage.started') as started_at,
       date_diff('millisecond',
                 min(ts) filter (where event = 'stage.started'),
                 min(ts) filter (where event = 'artifact.written')) / 1000.0 as seconds_to_seal,
       max(trace_id) as trace_id,
       'project_operational' as evidence_class
from {{ ref('stg_job_event') }}
where job_id is not null and attempt is not null
group by batch, job_id, attempt
having min(ts) filter (where event = 'stage.started') is not null
