with snapshots as (

    select * from {{ ref('stg_jobs') }}

),

with_history as (

    select
        *,
        row_number() over (
            partition by job_key
            order by ingest_date desc, loaded_at desc
        )                                               as snapshot_rank,
        min(ingest_date) over (partition by job_key)    as first_seen_date,
        max(ingest_date) over (partition by job_key)    as last_seen_date
    from snapshots

),

latest_run_per_company as (

    select
        company,
        max(ingest_date) as latest_ingest_date
    from snapshots
    group by company

)

select
    h.job_key,
    h.source_job_id,
    h.source,
    h.company,
    h.title,
    h.location,
    h.department,
    h.employment_type,
    h.job_url,
    h.description_html,
    h.posted_at,
    h.first_seen_date,
    h.last_seen_date,
    h.last_seen_date = l.latest_ingest_date             as is_active,
    {{ dbt.datediff("h.first_seen_date", "h.last_seen_date", "day") }} + 1
                                                        as days_seen
from with_history as h
inner join latest_run_per_company as l
    on h.company = l.company
where h.snapshot_rank = 1