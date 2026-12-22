-- every published estimate reaches runs of exactly as many clusters as it reports, from the same report bytes
select e.source_path, e.arm, e.n, count(distinct r.cluster) as clusters
from {{ ref('fct_study_estimate') }} e
left join {{ ref('fct_estimate_run') }} r
    on r.source_path = e.source_path and r.arm = e.arm and r.source_sha256 = e.source_sha256
group by 1, 2, 3
having count(distinct r.cluster) <> e.n
