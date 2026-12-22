-- which stored runs each published estimate aggregates; digests are those of the artifact store
select source_path, source_sha256, arm, cluster, group_id, detector, directory, run_origin, run, digest, result_sha256
from (
    select report_path as source_path, report_sha256 as source_sha256, * exclude (report_path, report_sha256)
    from {{ source('research', 'raw_estimate_run') }}
)
