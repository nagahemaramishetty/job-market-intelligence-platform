with job_skills as (

    select s.job_key, s.skill, s.category, d.role_category
    from {{ ref('stg_job_skills') }} s
    inner join {{ ref('data_jobs') }} d
        on s.job_key = d.job_key

),

role_totals as (

    select role_category, count(*) as total_jobs
    from {{ ref('data_jobs') }}
    group by role_category

    union all

    select 'All Data Roles', count(*)
    from {{ ref('data_jobs') }}

),

skill_counts as (

    select role_category, skill, category, count(distinct job_key) as jobs_mentioning
    from job_skills
    group by role_category, skill, category

    union all

    select 'All Data Roles', skill, category, count(distinct job_key)
    from job_skills
    group by skill, category

)

select
    c.role_category || ' | ' || c.skill                     as role_skill_key,
    c.role_category,
    c.skill,
    c.category,
    c.jobs_mentioning,
    t.total_jobs,
    round(100.0 * c.jobs_mentioning / t.total_jobs, 1)       as pct_of_role_jobs
from skill_counts c
inner join role_totals t
    on c.role_category = t.role_category