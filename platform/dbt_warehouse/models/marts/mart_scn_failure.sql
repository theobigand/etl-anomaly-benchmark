select scenario, recovered and stable as recovered, retried, failures, seconds, recovery_seconds,
       'synthetic operational scenario' as evidence_class
from {{ source('scenario', 'raw_scn_failures') }}
