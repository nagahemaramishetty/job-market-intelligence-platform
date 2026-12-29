create extension if not exists vector;

create schema if not exists bronze;
create schema if not exists silver;
create schema if not exists gold;

-- Raw API data: one row per job per daily snapshot
create table if not exists bronze.raw_job_postings (
    source       text        not null,
    company      text        not null,
    ingest_date  date        not null,
    file_name    text        not null,
    raw          jsonb       not null,
    loaded_at    timestamptz not null default now()
);

-- Which files have been loaded (makes the loader idempotent)
create table if not exists bronze.load_log (
    file_name    text        primary key,
    rows_loaded  integer     not null,
    loaded_at    timestamptz not null default now()
);

-- Raw LLM output: one row per enriched job
create table if not exists bronze.job_enrichment (
    job_key      text        primary key,
    skills       jsonb       not null,
    model        text        not null,
    enriched_at  timestamptz not null default now()
);

-- Embeddings of data job postings for semantic search / RAG
create table if not exists bronze.job_embeddings (
    job_key      text        primary key,
    embedding    vector(768) not null,
    model        text        not null,
    embedded_at  timestamptz not null default now()
);