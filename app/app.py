import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from warehouse.pg_client import get_pg_connection
from ai.ask_jobs import ask

load_dotenv()
st.set_page_config(page_title="Job Market Intelligence", layout="wide")


@st.cache_data(ttl=3600)
def query(sql, params=None):
    with get_pg_connection() as conn:
        cur = conn.execute(sql, params)
        cols = [c.name for c in cur.description]
        return pd.DataFrame(cur.fetchall(), columns=cols)

@st.cache_data(show_spinner=False)
def cached_ask(question):
    return ask(question)

jobs = query("select title, company, location, role_category, seniority, job_url from gold.data_jobs")
active = query("select count(*) as n from silver.jobs where is_active").n[0]
skills = query("""
    select role_category, skill, category, jobs_mentioning, total_jobs,
           pct_of_role_jobs::float as pct
    from gold.skill_demand
""")
trends = query("""
    select ingest_date,
           sum(open_jobs)::int as open_jobs,
           (sum(new_jobs) filter (where not is_first_day))::int as new_jobs
    from gold.daily_job_trends
    where ingest_date >= (select max(tracking_since) from gold.company_hiring_summary)
    group by ingest_date
    order by ingest_date
""")
companies = query("""
    select company, active_jobs, closed_jobs, tracking_since
    from gold.company_hiring_summary
    order by active_jobs desc
""")
trends["day"] = pd.to_datetime(trends.ingest_date).dt.strftime("%b %d")

st.title("Job Market Intelligence")
st.caption("Data roles at 17 tech companies, refreshed daily")

c1, c2, c3 = st.columns(3)
c1.metric("Active postings tracked", f"{active:,}")
c2.metric("Data roles", len(jobs))
c3.metric("Companies hiring for data", jobs.company.nunique())

tab_jobs, tab_skills, tab_trends, tab_cos, tab_ask = st.tabs(["Jobs", "Skills", "Trends", "Companies", "Ask"])

with tab_jobs:
    f1, f2, f3 = st.columns(3)
    roles = f1.multiselect("Role", sorted(jobs.role_category.unique()))
    levels = f2.multiselect("Seniority", sorted(jobs.seniority.unique()))
    picked = f3.multiselect("Company", sorted(jobs.company.unique()))

    shown = jobs
    if roles:
        shown = shown[shown.role_category.isin(roles)]
    if levels:
        shown = shown[shown.seniority.isin(levels)]
    if picked:
        shown = shown[shown.company.isin(picked)]

    st.subheader(f"{len(shown)} matching jobs")
    st.dataframe(
        shown,
        hide_index=True,
        width="stretch",
        column_config={"job_url": st.column_config.LinkColumn("Link", display_text="Open")},
    )

with tab_skills:
    role = st.selectbox("Role", sorted(skills.role_category.unique()))
    top = skills[skills.role_category == role].nlargest(15, "pct")
    st.caption(f"Share of {top.total_jobs.iloc[0]} postings that mention each skill")
    chart = alt.Chart(top).mark_bar().encode(
        x=alt.X("pct:Q", title="% of postings"),
        y=alt.Y("skill:N", sort="-x", title=None),
        tooltip=["skill", "category", "jobs_mentioning"],
    )
    st.altair_chart(chart, width="stretch")

with tab_trends:
    st.caption(f"All 17 companies, tracked together since {trends.ingest_date.min():%b %d}. "
               "Days with no pipeline run are skipped.")

    st.subheader("Open jobs")
    line = alt.Chart(trends).mark_line(point=True).encode(
        x=alt.X("day:O", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("open_jobs:Q", title=None, scale=alt.Scale(zero=False)),
        tooltip=["day", "open_jobs"],
    )
    st.altair_chart(line, width="stretch")

    st.subheader("New jobs since the previous run")
    bars = alt.Chart(trends.iloc[1:]).mark_bar().encode(
        x=alt.X("day:O", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("new_jobs:Q", title=None),
        tooltip=["day", "new_jobs"],
    )
    st.altair_chart(bars, width="stretch")

with tab_cos:
    per_co = jobs.groupby("company").size().rename("data_roles").reset_index()
    table = companies.merge(per_co, on="company", how="left").fillna({"data_roles": 0})
    st.dataframe(table.astype({"data_roles": int}), hide_index=True, width="stretch")

with tab_ask:
    st.caption("Ask open-ended questions about the postings. "
               "For exact filters (a specific skill, company or level), the Jobs tab is more reliable.")
    question = st.text_input("Question", placeholder="Which jobs involve building recommendation systems?")
    if question:
        with st.spinner("Searching postings and asking the local LLM..."):
            answer, hits = cached_ask(question)
        st.markdown(answer)
        st.markdown("**Sources**")
        for i, (_, title, company, location, level, url, sim) in enumerate(hits, 1):
            st.markdown(f"[{i}] [{title}]({url}) · {company} · {location} · match {sim:.2f}")