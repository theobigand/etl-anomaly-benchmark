-- accepted orders that were paid and not cancelled, with their amount
select o.order_id, o.ordered_at, c.tier, sum(l.qty * l.unit_price_cents)::bigint as amount_cents
from {{ ref('stg_scn_order') }} o
join {{ source('scenario', 'raw_scn_customers') }} c using (customer_id)
join {{ ref('stg_scn_line') }} l using (order_id)
where o.event_id not in (select event_id from {{ ref('int_scn_rejection') }})
  and o.order_id in (
      select order_id from {{ source('scenario', 'raw_scn_status') }} where status = 'paid'
      except
      select order_id from {{ source('scenario', 'raw_scn_status') }} where status = 'cancelled')
group by o.order_id, o.ordered_at, c.tier
