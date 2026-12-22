select event_id, order_id, line_no, sku, qty, unit_price_cents
from {{ source('scenario', 'raw_scn_lines') }}
qualify row_number() over (partition by order_id, line_no order by event_id) = 1
