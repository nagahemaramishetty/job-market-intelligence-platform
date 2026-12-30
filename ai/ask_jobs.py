import argparse

from dotenv import load_dotenv
from ollama import chat

from ai.enrich_skills import clean_html
from ai.search_jobs import search
from warehouse.pg_client import get_pg_connection

LLM = "llama3.2:3b"

DETAILS = """
select j.job_key, j.description_html,
       coalesce(string_agg(s.skill, ', ' order by s.skill), '') as skills
from silver.jobs j
left join silver.stg_job_skills s on s.job_key = j.job_key
where j.job_key = any(%s)
group by j.job_key, j.description_html
"""

PROMPT = """Answer the question using ONLY the job postings below.
Refer to jobs by title and company. If they don't answer the question, say so.
Never make up jobs, salaries or requirements.
Only include a job if its own posting text clearly supports it, and cite it as [n].

{context}

Question: {question}"""


def build_context(hits, details):
    blocks = []
    for n, (key, title, company, location, level, _, _) in enumerate(hits, 1):
        desc, skills = details.get(key, ("", ""))
        blocks.append(f"[{n}] {title} | {company} | {location} | {level}\n"
                      f"Skills: {skills or 'n/a'}\n{clean_html(desc)[:700]}")
    return "\n\n".join(blocks)


def ask(question, k=5, remote=False, levels=None):
    hits = search(question, k=k, remote=remote, levels=levels)
    if not hits:
        return "No matching jobs found.", []

    with get_pg_connection() as conn:
        rows = conn.execute(DETAILS, ([h[0] for h in hits],)).fetchall()
    details = {key: (desc, skills) for key, desc, skills in rows}

    prompt = PROMPT.format(context=build_context(hits, details), question=question)
    reply = chat(model=LLM, messages=[{"role": "user", "content": prompt}],
                 options={"temperature": 0, "num_ctx": 4096})
    return reply.message.content, hits


if __name__ == "__main__":
    load_dotenv()
    p = argparse.ArgumentParser()
    p.add_argument("question", nargs="+")
    p.add_argument("--remote", action="store_true")
    p.add_argument("--level", action="append")
    args = p.parse_args()

    answer, hits = ask(" ".join(args.question), remote=args.remote, levels=args.level)
    print(answer, "\n\nSources:")
    for n, (_, title, company, *_rest, url, sim) in enumerate(hits, 1):
        print(f"[{n}] {title} | {company} | {url}")