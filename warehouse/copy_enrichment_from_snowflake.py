import json
import logging

from dotenv import load_dotenv
from psycopg.types.json import Jsonb

from warehouse.pg_client import get_pg_connection
from warehouse.snowflake_client import get_connection

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("snowflake.connector").setLevel(logging.WARNING)

SELECT_SQL = "select job_key, skills, model, enriched_at from JOB_MARKET.BRONZE.JOB_ENRICHMENT"
INSERT_SQL = """
insert into bronze.job_enrichment (job_key, skills, model, enriched_at)
values (%s, %s, %s, %s)
on conflict (job_key) do nothing
"""


def main():
    load_dotenv()

    sf = get_connection()
    try:
        cur = sf.cursor()
        cur.execute(SELECT_SQL)
        rows = cur.fetchall()
    finally:
        sf.close()
    logging.info("read %d rows from Snowflake", len(rows))

    to_insert = [(job_key, Jsonb(json.loads(skills)), model, enriched_at)
                 for job_key, skills, model, enriched_at in rows]

    with get_pg_connection() as pg:
        with pg.transaction():
            with pg.cursor() as cur:
                cur.executemany(INSERT_SQL, to_insert)
    logging.info("inserted into Postgres (existing job_keys skipped)")


if __name__ == "__main__":
    main()