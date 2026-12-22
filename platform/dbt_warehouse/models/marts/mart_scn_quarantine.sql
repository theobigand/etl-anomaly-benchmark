select event_id, order_id, reason, 'synthetic operational scenario' as evidence_class
from {{ ref('int_scn_rejection') }}
