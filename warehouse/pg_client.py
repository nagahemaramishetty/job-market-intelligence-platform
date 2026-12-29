import os

import psycopg


def get_pg_connection():
    return psycopg.connect(
        host=os.environ["PG_HOST"],
        port=os.environ["PG_PORT"],
        dbname=os.environ["PG_DATABASE"],
        user=os.environ["PG_USER"],
        password=os.environ.get("PG_PASSWORD") or None,
        autocommit=True,
    )