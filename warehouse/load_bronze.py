"""Load one day's raw job files into Snowflake's bronze layer.

Flow: raw JSON -> NDJSON (one job per line) -> PUT to internal stage -> COPY INTO bronze table.
Usage: python warehouse/load_bronze.py [YYYY-MM-DD]   (defaults to today)
"""
import json
import logging
import sys
from datetime import date
from pathlib import Path

from snowflake_client import get_connection

RAW_DIR = Path("data/raw")
STAGED_DIR = Path("data/staged")
STAGE = "@BRONZE.RAW_STAGE"

COPY_SQL = """
COPY INTO BRONZE.RAW_JOB_POSTINGS (source, company, ingest_date, file_name, raw)
FROM (
    SELECT
        SPLIT_PART(METADATA$FILENAME, '/', 1),
        SPLIT_PART(SPLIT_PART(METADATA$FILENAME, '/', 3), '.', 1),
        TO_DATE(SPLIT_PART(METADATA$FILENAME, '/', 2)),
        METADATA$FILENAME,
        $1
    FROM @BRONZE.RAW_STAGE
)
FILE_FORMAT = (FORMAT_NAME = 'BRONZE.JSON_FORMAT')
"""

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)
logging.getLogger("snowflake.connector").setLevel(logging.WARNING)


def extract_jobs(source, payload):
    """Greenhouse wraps jobs in {"jobs": [...]}; Lever returns a plain list."""
    if source == "greenhouse":
        return payload["jobs"]
    return payload


def to_ndjson(raw_file, source, run_date):
    """Write one job per line to data/staged/<source>/<date>/<company>.ndjson."""
    payload = json.loads(raw_file.read_text(encoding="utf-8"))
    jobs = extract_jobs(source, payload)

    out_dir = STAGED_DIR / source / run_date
    out_dir.mkdir(parents=True, exist_ok=True)
    out_file = out_dir / f"{raw_file.stem}.ndjson"

    with open(out_file, "w", encoding="utf-8") as f:
        for job in jobs:
            f.write(json.dumps(job, ensure_ascii=False) + "\n")
    return out_file, len(jobs)


def main():
    run_date = sys.argv[1] if len(sys.argv) > 1 else date.today().isoformat()
    raw_files = sorted(RAW_DIR.glob(f"*/{run_date}/*.json"))
    if not raw_files:
        logger.error("No raw files found for %s", run_date)
        sys.exit(1)

    conn = get_connection()
    try:
        cur = conn.cursor()

        for raw_file in raw_files:
            source = raw_file.parent.parent.name
            ndjson_file, job_count = to_ndjson(raw_file, source, run_date)
            cur.execute(
                f"PUT file://{ndjson_file.resolve()} {STAGE}/{source}/{run_date}/ "
                "AUTO_COMPRESS=TRUE"
            )
            logger.info("%s/%s: %d jobs staged", source, raw_file.stem, job_count)

        cur.execute(COPY_SQL)
        columns = [col[0].lower() for col in cur.description]
        for row in cur.fetchall():
            result = dict(zip(columns, row))
            logger.info(
                "COPY: %s | %s | rows loaded: %s",
                result.get("file", "-"), result.get("status"), result.get("rows_loaded", 0),
            )
    finally:
        conn.close()


if __name__ == "__main__":
    main()