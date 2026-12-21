with active_jobs as (

    select *
    from {{ ref('jobs') }}
    where is_active

),

categorized as (

    select
        job_key,
        company,
        source,
        title,
        location,
        department,
        job_url,
        posted_at,
        first_seen_date,
                case
            when lower(title) like '%data engineer%'
              or lower(title) like '%data platform engineer%'  then 'Data Engineer'
            when lower(title) like '%analytics engineer%'      then 'Analytics Engineer'
            when lower(title) like '%data scien%'              then 'Data Scientist'
            when lower(title) like '%machine learning%'
              or lower(title) like '%ml engineer%'             then 'ML Engineer'
            when lower(title) like '%data analyst%'
              or lower(title) like '%business intelligence%'
              or lower(title) like '%bi analyst%'              then 'Data / BI Analyst'
            else null
        end as role_category
    from active_jobs

)

select *
from categorized
where role_category is not null