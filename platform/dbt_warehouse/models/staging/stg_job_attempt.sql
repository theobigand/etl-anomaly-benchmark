select source, line_no, kind, batch, job_id, attempt, status, returncode, failure_class,
       peak_scratch_bytes, study, protocol, detector, category, run_ref,
       status in ('ok', 'completed') as succeeded,
       status in ('deferred', 'duplicate') as not_run
from {{ source('operations', 'job_attempt') }}
