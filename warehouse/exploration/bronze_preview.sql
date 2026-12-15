-- Exploration: preview titles/locations/urls from bronze across both sources.
-- Draft logic for the future silver model (dbt, Step 3).
SELECT
    source,
    company,
    COALESCE(raw:title, raw:text)::STRING                     AS title,
    COALESCE(raw:location:name, raw:categories:location)::STRING AS location,
    COALESCE(raw:absolute_url, raw:hostedUrl)::STRING         AS url
FROM BRONZE.RAW_JOB_POSTINGS
WHERE ingest_date = '2026-12-15'
  AND COALESCE(raw:title, raw:text)::STRING ILIKE '%data%'
LIMIT 20;