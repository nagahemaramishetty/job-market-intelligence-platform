import logging

from dotenv import load_dotenv
from ollama import embed

from ai.enrich_skills import clean_html
from warehouse.pg_client import get_pg_connection

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)

MODEL = "nomic-embed-text"
MAX_CHARS = 4000
BATCH = 10

PENDING = """
select d.job_key, d.title, d.company, d.location, d.role_category, d.seniority, j.description_html
from gold.data_jobs d
join silver.jobs j on d.job_key = j.job_key
where not exists (select 1 from bronze.job_embeddings e where e.job_key = d.job_key)
"""

INSERT = "insert into bronze.job_embeddings (job_key, embedding, model) values (%s, %s::vector, %s)"


def to_doc(title, company, location, role, level, desc):
    head = f"{title} at {company}. Location: {location or 'Unknown'}. Role: {role}. Level: {level}."
    return f"search_document: {head}\n{clean_html(desc)}"[:MAX_CHARS]


def main():
    load_dotenv()
    with get_pg_connection() as conn:
        jobs = conn.execute(PENDING).fetchall()
        logging.info("%d jobs to embed", len(jobs))

        for i in range(0, len(jobs), BATCH):
            chunk = jobs[i:i + BATCH]
            vecs = embed(model=MODEL, input=[to_doc(*r[1:]) for r in chunk]).embeddings

            with conn.transaction():
                conn.cursor().executemany(INSERT, [(r[0], str(v), MODEL) for r, v in zip(chunk, vecs)])
            logging.info("embedded %d/%d", min(i + BATCH, len(jobs)), len(jobs))


if __name__ == "__main__":
    main()