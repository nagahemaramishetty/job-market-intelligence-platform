with located as (

    select
        case
            when location is null or trim(location) in ('', 'N/A') then 'Unknown'
            else trim(location)
        end as location,
        company,
        role_category
    from {{ ref('data_jobs') }}

)

select
    location,
    case
        when lower(location) like '%remote%' then 'Remote'
        when lower(location) like '%hybrid%' then 'Hybrid'
        when location = 'Unknown'            then 'Unknown'
        else 'On-site'
    end                                      as work_mode,
    count(*)                                 as data_jobs,
    count(distinct company)                  as companies_hiring
from located
group by location