-- drift, quality and gated action per monitored window of the deployed model
select *, 'synthetic operational scenario' as evidence_class
from {{ source('scenario', 'raw_model_window') }}
