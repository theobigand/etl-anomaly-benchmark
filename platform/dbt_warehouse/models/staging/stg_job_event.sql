select ts, event, batch, job_id, attempt, final_status, failure_class, duration_s, trace_id, run_ref
from {{ source('operations', 'job_event') }}
