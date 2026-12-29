-- Silver: one row per job per daily snapshot, with clean named columns for both APIs.
with bronze as (

    select source, company, ingest_date, loaded_at, raw
    from {{ source('bronze', 'raw_job_postings') }}

),

standardized as (

    select
        source,
        company,
        source || '-' || (raw->>'id')                                    as job_key,
        raw->>'id'                                                        as source_job_id,
        case when source = 'greenhouse' then raw->>'title'
             else raw->>'text' end                                        as title,
        case when source = 'greenhouse' then raw->'location'->>'name'
             else raw->'categories'->>'location' end                      as location,
        case when source = 'greenhouse' then raw->'departments'->0->>'name'
             else raw->'categories'->>'team' end                          as department,
        case when source = 'lever' then raw->'categories'->>'commitment'
             end                                                          as employment_type,
        case when source = 'greenhouse' then raw->>'absolute_url'
             else raw->>'hostedUrl' end                                   as job_url,
        case when source = 'greenhouse' then raw->>'content'
             else raw->>'description' end                                 as description_html,
        case when source = 'greenhouse' then (raw->>'first_published')::timestamptz
             else to_timestamp((raw->>'createdAt')::bigint / 1000.0) end  as posted_at,
        ingest_date,
        loaded_at
    from bronze

)

select * from standardized