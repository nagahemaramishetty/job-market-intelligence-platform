with bronze as (

    select * from {{ source('bronze', 'raw_job_postings') }}

),

standardized as (

    select
        -- identifiers
        source,
        company,
        source || '-' || raw:id::string                 as job_key,
        raw:id::string                                  as source_job_id,

        -- descriptive fields
        case source
            when 'greenhouse' then raw:title::string
            when 'lever'      then raw:text::string
        end                                             as title,

        case source
            when 'greenhouse' then raw:location:name::string
            when 'lever'      then raw:categories:location::string
        end                                             as location,

        case source
            when 'greenhouse' then raw:departments[0]:name::string
            when 'lever'      then raw:categories:team::string
        end                                             as department,

        case source
            when 'lever' then raw:categories:commitment::string
        end                                             as employment_type,

        case source
            when 'greenhouse' then raw:absolute_url::string
            when 'lever'      then raw:hostedUrl::string
        end                                             as job_url,

        case source
            when 'greenhouse' then raw:content::string
            when 'lever'      then raw:description::string
        end                                             as description_html,

        -- dates
        case source
            when 'greenhouse' then raw:first_published::timestamp_tz
            when 'lever'      then to_timestamp_tz(raw:createdAt::number, 3)
        end                                             as posted_at,

        -- lineage
        ingest_date,
        loaded_at

    from bronze

)

select * from standardized