
with job_skills as (

    select s.job_key, s.skill, s.category
    from {{ ref('stg_job_skills') }} s
    inner join {{ ref('data_jobs') }} d
        on s.job_key = d.job_key

),

total as (

    select count(*) as total_data_jobs
    from {{ ref('data_jobs') }}

)

select
    j.skill,
    j.category,
    count(distinct j.job_key)                                        as jobs_mentioning,
    round(100.0 * count(distinct j.job_key) / t.total_data_jobs, 1)  as pct_of_data_jobs
from job_skills j
cross join total t
group by j.skill, j.category, t.total_data_jobs