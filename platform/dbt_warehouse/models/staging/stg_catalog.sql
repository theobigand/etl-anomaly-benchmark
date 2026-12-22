select dataset_id, kind, group_id, licence, version, partition,
       coalesce(protected_reserve, false) as protected_reserve, exposure, disposition, registry
from {{ source('research', 'raw_catalog') }}
