with counts as (

    select role_category, seniority, count(*) as open_jobs
    from {{ ref('data_jobs') }}
    group by role_category, seniority

    union all

    select 'All Data Roles', seniority, count(*)
    from {{ ref('data_jobs') }}
    group by seniority

)

select
    role_category || ' | ' || seniority as role_seniority_key,
    role_category,
    seniority,
    open_jobs
from counts