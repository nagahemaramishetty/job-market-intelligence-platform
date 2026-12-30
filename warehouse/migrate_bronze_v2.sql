begin;

create table if not exists bronze.job_sightings (
    source      text not null,
    company     text not null,
    job_id      text not null,
    ingest_date date not null,
    primary key (source, job_id, ingest_date)
);

insert into bronze.job_sightings (source, company, job_id, ingest_date)
select distinct source, company, raw->>'id', ingest_date
from bronze.raw_job_postings
on conflict do nothing;

alter table bronze.raw_job_postings
    add column if not exists job_id text generated always as (raw->>'id') stored,
    add column if not exists content_hash text generated always as (md5(raw::text)) stored;

delete from bronze.raw_job_postings r
using (
    select ctid, row_number() over (
        partition by source, job_id, content_hash
        order by ingest_date, loaded_at
    ) as rn
    from bronze.raw_job_postings
) d
where r.ctid = d.ctid and d.rn > 1;

create unique index if not exists raw_job_postings_version_uq
    on bronze.raw_job_postings (source, job_id, content_hash);

commit;

vacuum full bronze.raw_job_postings;