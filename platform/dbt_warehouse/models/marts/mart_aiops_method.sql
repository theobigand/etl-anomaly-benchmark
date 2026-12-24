-- detection, diagnosis and prediction methods compared on simulated periods
select *, 'synthetic operational scenario' as evidence_class
from {{ source('scenario', 'raw_aiops_method') }}
