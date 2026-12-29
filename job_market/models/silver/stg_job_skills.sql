with enrichment as (

    select job_key, skills, model
    from {{ source('bronze', 'job_enrichment') }}

),

flattened as (

    select
        e.job_key,
        lower(trim(s.value::string)) as raw_skill,
        e.model
    from enrichment e,
         lateral flatten(input => e.skills) s

)

select distinct
    f.job_key,
    d.skill,
    d.category,
    f.model
from flattened f
inner join {{ ref('skill_dictionary') }} d
    on f.raw_skill = d.raw_skill