select 'dim_dataset' as model from {{ ref('dim_dataset') }} group by kind, dataset_id having count(*) > 1
union all
select 'int_job' from {{ ref('int_job') }} group by batch, job_id having count(*) > 1
union all
select 'mart_job_duration' from {{ ref('mart_job_duration') }} group by batch, job_id, attempt having count(*) > 1
union all
select 'mart_failure_episode' from {{ ref('mart_failure_episode') }} group by batch, failure_class having count(*) > 1
union all
select 'fct_study_estimate' from {{ ref('fct_study_estimate') }} group by study, report, arm having count(*) > 1
union all
select 'mart_job_recovery' from {{ ref('mart_job_recovery') }} group by batch, job_id having count(*) > 1
union all
select 'fct_estimate_run' from {{ ref('fct_estimate_run') }}
group by source_path, arm, directory, run having count(*) > 1
union all
select 'mart_connector_delivery' from {{ ref('mart_connector_delivery') }} group by batch, connector having count(*) > 1
union all
select 'mart_aiops_method' from {{ ref('mart_aiops_method') }} group by pool, task, method having count(*) > 1
