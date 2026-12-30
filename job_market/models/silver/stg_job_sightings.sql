select
    source,
    company,
    source || '-' || job_id as job_key,
    ingest_date
from {{ source('bronze', 'job_sightings') }}