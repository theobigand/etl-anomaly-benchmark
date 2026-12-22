select event_id, order_id, customer_id, ordered_at
from {{ source('scenario', 'raw_scn_orders') }}
qualify row_number() over (partition by order_id order by ordered_at, event_id) = 1
