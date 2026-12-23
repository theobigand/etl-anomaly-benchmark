-- root-cause and prediction methods compared on held-out synthetic runs
select *, 'synthetic operational scenario' as evidence_class
from {{ source('scenario', 'raw_aiops_method') }}
