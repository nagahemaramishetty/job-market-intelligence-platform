import html
import json
import logging
import re
import sys

from dotenv import load_dotenv
from ollama import chat
from pydantic import BaseModel

from warehouse.snowflake_client import get_connection

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("snowflake.connector").setLevel(logging.WARNING)
logging.getLogger("httpx").setLevel(logging.WARNING)

MODEL = "llama3.2:3b"
MAX_CHARS = 6000

SYSTEM_PROMPT = """You extract technical skills from job postings.
Return only tools, programming languages, platforms and frameworks
(e.g. Python, SQL, Spark, AWS, dbt, PyTorch). Use their official names.
Do not include soft skills, degrees or job duties.
If no technical skills are mentioned, return an empty list."""

PENDING_JOBS_SQL = """
select d.job_key, d.title, j.description_html
from JOB_MARKET.GOLD.DATA_JOBS d
join JOB_MARKET.SILVER.JOBS j
  on d.job_key = j.job_key
where not exists (
    select 1
    from JOB_MARKET.BRONZE.JOB_ENRICHMENT e
    where e.job_key = d.job_key
)
"""

INSERT_SQL = """
insert into JOB_MARKET.BRONZE.JOB_ENRICHMENT (job_key, skills, model)
select %s, parse_json(%s), %s
"""


class JobSkills(BaseModel):
    skills: list[str]


def clean_html(raw):
    if not raw:
        return ""
    text = html.unescape(raw)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"\s+", " ", text).strip()
    return text[:MAX_CHARS]


def fetch_pending_jobs(conn):
    cur = conn.cursor()
    try:
        cur.execute(PENDING_JOBS_SQL)
        return cur.fetchall()
    finally:
        cur.close()


def extract_skills(title, description):
    response = chat(
        model=MODEL,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": f"Job title: {title}\n\n{description}"},
        ],
        format=JobSkills.model_json_schema(),
        options={"temperature": 0, "num_ctx": 4096},
    )
    return JobSkills.model_validate_json(response.message.content).skills


def save_skills(conn, job_key, skills):
    cur = conn.cursor()
    try:
        cur.execute(INSERT_SQL, (job_key, json.dumps(skills), MODEL))
    finally:
        cur.close()


def main():
    load_dotenv()
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else None

    conn = get_connection()
    try:
        jobs = fetch_pending_jobs(conn)
        if limit:
            jobs = jobs[:limit]
        logging.info("enriching %d jobs with %s", len(jobs), MODEL)

        succeeded, failed = 0, 0
        for i, (job_key, title, description_html) in enumerate(jobs, start=1):
            try:
                skills = extract_skills(title, clean_html(description_html))
                save_skills(conn, job_key, skills)
                succeeded += 1
                logging.info("[%d/%d] %s -> %s", i, len(jobs), job_key, skills)
            except Exception as e:
                failed += 1
                logging.error("[%d/%d] %s failed: %s", i, len(jobs), job_key, e)

        logging.info("done: %d succeeded, %d failed", succeeded, failed)
    finally:
        conn.close()


if __name__ == "__main__":
    main()