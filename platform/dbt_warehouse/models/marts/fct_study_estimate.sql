-- published estimates with the report they come from; values are copied, never recomputed
select study, report, arm, n, curators, mean, median, ci_low, ci_high, source_path, source_sha256
from {{ source('research', 'raw_study_arm') }}
