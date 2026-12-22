(select day, tier, orders, amount_cents from {{ ref('mart_scn_daily_revenue') }}
 except all
 select day, tier, orders, amount_cents from {{ source('scenario', 'raw_scn_expected_revenue') }})
union all
(select day, tier, orders, amount_cents from {{ source('scenario', 'raw_scn_expected_revenue') }}
 except all
 select day, tier, orders, amount_cents from {{ ref('mart_scn_daily_revenue') }})
