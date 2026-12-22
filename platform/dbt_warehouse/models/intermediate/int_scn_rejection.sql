-- the order contract, one row per rejected event and reason
with line_check as (
    select l.event_id,
           bool_or(p.sku is null) as unknown_product,
           bool_or(l.qty <= 0 or l.unit_price_cents < 0) as invalid_amount
    from {{ ref('stg_scn_line') }} l
    left join {{ source('scenario', 'raw_scn_products') }} p using (sku)
    group by l.event_id
)
select o.event_id, o.order_id, 'unknown_customer' as reason
from {{ ref('stg_scn_order') }} o
left join {{ source('scenario', 'raw_scn_customers') }} c using (customer_id)
where c.customer_id is null
union all
select o.event_id, o.order_id, 'unknown_product'
from {{ ref('stg_scn_order') }} o join line_check k using (event_id) where k.unknown_product
union all
select o.event_id, o.order_id, 'invalid_amount'
from {{ ref('stg_scn_order') }} o join line_check k using (event_id) where k.invalid_amount
