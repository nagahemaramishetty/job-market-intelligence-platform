import argparse

from dotenv import load_dotenv
from ollama import embed

from warehouse.pg_client import get_pg_connection

MODEL = "nomic-embed-text"

SEARCH = """
select d.job_key, d.title, d.company, d.location, d.seniority, d.job_url,
       1 - (e.embedding <=> %(vec)s::vector) as similarity
from bronze.job_embeddings e
join gold.data_jobs d on d.job_key = e.job_key
where (not %(remote)s or d.location ilike '%%remote%%')
  and (%(levels)s::text[] is null or d.seniority = any(%(levels)s))
order by e.embedding <=> %(vec)s::vector
limit %(k)s
"""


def search(question, k=5, remote=False, levels=None):
    vec = str(embed(model=MODEL, input=f"search_query: {question}").embeddings[0])
    params = {"vec": vec, "remote": remote, "levels": levels, "k": k}
    with get_pg_connection() as conn:
        return conn.execute(SEARCH, params).fetchall()


if __name__ == "__main__":
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("question", nargs="+")
    p.add_argument("--remote", action="store_true")
    p.add_argument("--level", action="append")
    args = p.parse_args()
    for _, title, company, location, level, _, sim in search(" ".join(args.question), remote=args.remote, levels=args.level):
        print(f"{sim:.3f}  {title} | {company} | {location} | {level}")