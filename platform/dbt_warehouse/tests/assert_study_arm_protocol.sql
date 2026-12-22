-- every published arm is "protocol|operator|intensity|scope" with a protocol the benchmark defines
select arm from {{ ref('fct_study_estimate') }}
where split_part(arm, '|', 1) not in ('P-TAB', 'P-TS', 'P-SEQ', 'P-REL', 'P-NEST')
