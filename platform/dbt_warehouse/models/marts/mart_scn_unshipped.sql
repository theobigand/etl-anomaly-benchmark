select order_id, 'synthetic operational scenario' as evidence_class
from {{ ref('int_scn_paid_order') }}
where order_id not in (select order_id from {{ source('scenario', 'raw_scn_shipments') }})
