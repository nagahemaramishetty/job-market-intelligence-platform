with daily_open as (

    select
        ingest_date,
        company,
        count(*) as open_jobs
    from {{ ref('stg_job_sightings') }}
    group by ingest_date, company

),

daily_new as (

    select
        first_seen_date as ingest_date,
        company,
        count(*) as new_jobs
    from {{ ref('jobs') }}
    group by first_seen_date, company

),

company_start as (

    select
        company,
        min(ingest_date) as tracking_start_date
    from {{ ref('stg_job_sightings') }}
    group by company

)

select
    o.ingest_date,
    o.company,
    o.open_jobs,
    coalesce(n.new_jobs, 0)                 as new_jobs,
    o.ingest_date = c.tracking_start_date   as is_first_day
from daily_open o
left join daily_new n
    on o.ingest_date = n.ingest_date
   and o.company = n.company
inner join company_start c
    on o.company = c.company