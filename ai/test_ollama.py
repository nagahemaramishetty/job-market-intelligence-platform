from typing import Literal

from ollama import chat
from pydantic import BaseModel


class JobInfo(BaseModel):
    skills: list[str]
    seniority: Literal["Intern", "Junior", "Mid", "Senior", "Staff+", "Manager", "Unknown"]
    work_mode: Literal["Remote", "Hybrid", "On-site", "Unknown"]
    city: str | None
    country: str | None


SYSTEM_PROMPT = """You extract structured data from job postings.
Rules:
- skills: technical tools and languages only (e.g. Python, SQL, dbt). Use their official names.
- seniority: pick from the allowed values. "Staff+" means Staff, Principal or Distinguished.
- city: only if a real city is written in the posting, otherwise null.
- country: the country name if stated or obvious from the city, otherwise null.
- Never guess. If something is not stated, use "Unknown" or null."""

description = """Senior Data Engineer - Remote (US). Build pipelines with
Python, SQL, Airflow, dbt and Snowflake. 5+ years of experience required."""

response = chat(
    model="llama3.2:3b",
    messages=[
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": description},
    ],
    format=JobInfo.model_json_schema(),
    options={"temperature": 0},
)

info = JobInfo.model_validate_json(response.message.content)
print(info)