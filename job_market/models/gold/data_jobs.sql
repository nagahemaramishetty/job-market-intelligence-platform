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
        end as role_category,
        case
            when lower(title) like '%intern%'
             and lower(title) not like '%internal%'
             and lower(title) not like '%international%'      then 'Intern'
            when lower(title) like '%manager%'
              or lower(title) like '%director%'
              or lower(title) like '%head of%'                 then 'Manager'
            when lower(title) like '%staff%'
              or lower(title) like '%principal%'
              or lower(title) like '%distinguished%'           then 'Staff+'
            when lower(title) like '%senior%'
              or lower(title) like '%sr.%'
              or lower(title) like '%sr %'
              or lower(title) like 'lead %'                    then 'Senior'  
            when lower(title) like '%junior%'
              or lower(title) like '%jr%'
              or lower(title) like '%new grad%'
              or lower(title) like '%early career%'           then 'Junior'
            when lower(title) like '% ii%'                     then 'Mid'
            else 'Not specified'
        end as seniority
    from active_jobs

)

select *
from categorized
where role_category is not null
  and lower(title) not like '%product manager%'
  and lower(title) not like '%program manager%'
  and lower(title) not like '%solutions architect%'
  and lower(title) not like '%developer advocate%'  