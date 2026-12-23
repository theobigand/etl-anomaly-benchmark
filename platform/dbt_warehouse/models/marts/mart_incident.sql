-- diagnosed incidents of the synthetic scenarios; candidates, never verified causes
select *, 'synthetic operational scenario' as evidence_class
from {{ source('scenario', 'raw_incident') }}
