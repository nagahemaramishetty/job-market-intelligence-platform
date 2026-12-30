with versions as (

    select
        *,
        row_number() over (
            partition by job_key
            order by ingest_date desc, loaded_at desc
        ) as version_rank
    from {{ ref('stg_jobs') }}

),

seen as (

    select
        job_key,
        min(ingest_date) as first_seen_date,
        max(ingest_date) as last_seen_date
    from {{ ref('stg_job_sightings') }}
    group by job_key

),

latest_run_per_company as (

    select
        company,
        max(ingest_date) as latest_ingest_date
    from {{ ref('stg_job_sightings') }}
    group by company

)

select
    v.job_key,
    v.source_job_id,
    v.source,
    v.company,
    v.title,
    v.location,
    v.department,
    v.employment_type,
    v.job_url,
    v.description_html,
    v.posted_at,
    s.first_seen_date,
    s.last_seen_date,
    s.last_seen_date = l.latest_ingest_date             as is_active,
    {{ dbt.datediff("s.first_seen_date", "s.last_seen_date", "day") }} + 1
                                                        as days_seen
from versions as v
inner join seen as s
    on v.job_key = s.job_key
inner join latest_run_per_company as l
    on v.company = l.company
where v.version_rank = 1