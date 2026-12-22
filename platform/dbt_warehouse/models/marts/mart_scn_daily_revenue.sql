select substr(ordered_at, 1, 10) as day, tier, count(*)::bigint as orders,
       sum(amount_cents)::bigint as amount_cents,
       'synthetic operational scenario' as evidence_class
from {{ ref('int_scn_paid_order') }}
group by all
