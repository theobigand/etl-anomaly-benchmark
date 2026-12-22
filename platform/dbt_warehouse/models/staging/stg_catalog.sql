select dataset_id, kind, group_id, licence, licence_evidence, publisher_version, acquisition_revision, content_hash, partition,
       coalesce(protected_reserve, false) as protected_reserve, exposure, disposition, registry
from {{ source('research', 'raw_catalog') }}
