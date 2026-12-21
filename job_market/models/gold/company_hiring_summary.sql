-- Gold: one row per company. Answers "who is hiring the most right now?"
select
    company,
    source,
    count(*)                                          as total_jobs_seen,
    sum(case when is_active then 1 else 0 end)        as active_jobs,
    sum(case when not is_active then 1 else 0 end)    as closed_jobs,
    min(first_seen_date)                              as tracking_since,
    max(last_seen_date)                               as latest_ingest_date
from {{ ref('jobs') }}
group by company, source