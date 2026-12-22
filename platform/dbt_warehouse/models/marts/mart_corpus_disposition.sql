select kind, disposition, coalesce(exposure, 'not_recorded') as exposure, protected_reserve,
       count(*) as datasets, count(licence) as with_licence
from {{ ref('dim_dataset') }}
group by all
