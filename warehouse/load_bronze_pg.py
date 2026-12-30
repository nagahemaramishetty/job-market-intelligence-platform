import hashlib
import json
import logging
import sys
from pathlib import Path

from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from warehouse.pg_client import get_pg_connection

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

RAW_DIR = Path("data/raw")

INSERT_JOB_SQL = """
insert into bronze.raw_job_postings (source, company, ingest_date, file_name, raw)
values (%s, %s, %s, %s, %s)
on conflict (source, job_id, content_hash) do nothing
"""
DELETE_SIGHTINGS_SQL = "delete from bronze.job_sightings where source = %s and company = %s and ingest_date = %s"
INSERT_SIGHTING_SQL = """
insert into bronze.job_sightings (source, company, job_id, ingest_date)
values (%s, %s, %s, %s)
on conflict do nothing
"""
COUNT_VERSIONS_SQL = "select count(*) from bronze.raw_job_postings where file_name = %s"
DELETE_FILE_SQL = "delete from bronze.raw_job_postings where file_name = %s"
UPSERT_LOG_SQL = """
insert into bronze.load_log (file_name, rows_loaded, file_hash)
values (%s, %s, %s)
on conflict (file_name) do update
set rows_loaded = excluded.rows_loaded,
    file_hash   = excluded.file_hash,
    loaded_at   = now()
"""
LOADED_FILES_SQL = "select file_name, file_hash from bronze.load_log"


def file_key(path):
    return f"{path.parts[-3]}/{path.parts[-2]}/{path.name}"


def file_hash(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def extract_jobs(source, payload):
    if source == "greenhouse":
        return payload.get("jobs", [])
    return payload


def load_file(conn, path, content_hash):
    source, ingest_date, company = path.parts[-3], path.parts[-2], path.stem
    key = file_key(path)
    jobs = extract_jobs(source, json.loads(path.read_text()))
    rows = [(source, company, ingest_date, key, Jsonb(job)) for job in jobs]
    seen = [(source, company, str(job["id"]), ingest_date) for job in jobs]
    with conn.transaction():
        with conn.cursor() as cur:
            cur.execute(DELETE_FILE_SQL, (key,))
            cur.executemany(INSERT_JOB_SQL, rows)
            cur.execute(DELETE_SIGHTINGS_SQL, (source, company, ingest_date))
            cur.executemany(INSERT_SIGHTING_SQL, seen)
            cur.execute(UPSERT_LOG_SQL, (key, len(rows), content_hash))
            versions = cur.execute(COUNT_VERSIONS_SQL, (key,)).fetchone()[0]
    return len(rows), versions


def main():
    load_dotenv()
    pattern = f"*/{sys.argv[1]}/*.json" if len(sys.argv) > 1 else "*/*/*.json"
    files = sorted(RAW_DIR.glob(pattern))

    with get_pg_connection() as conn:
        with conn.cursor() as cur:
            cur.execute(LOADED_FILES_SQL)
            known = dict(cur.fetchall())

        new, changed, skipped = 0, 0, 0
        for path in files:
            key, content_hash = file_key(path), file_hash(path)
            if known.get(key) == content_hash:
                skipped += 1
                continue
            rows, versions = load_file(conn, path, content_hash)
            if key in known:
                changed += 1
                logging.info("reloaded %s (%d jobs, %d new versions)", key, rows, versions)
            else:
                new += 1
                logging.info("loaded %s (%d jobs, %d new versions)", key, rows, versions)

        logging.info("done: %d new, %d reloaded, %d unchanged (skipped)", new, changed, skipped)


if __name__ == "__main__":
    main()