import altair as alt
import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from ai.ask_jobs import ask
from warehouse.pg_client import get_pg_connection

load_dotenv()
st.set_page_config(page_title="Job Market Intelligence", layout="wide")

RED = "#FF4B4B"
BG = "#121212"

st.markdown(f"""
<style>
.footer {{
    position: fixed; bottom: 0; left: 0; right: 0; z-index: 100;
    padding: 8px; text-align: center; font-size: 0.85rem;
    color: rgba(250, 250, 250, 0.6); background: {BG};
}}
.block-container {{ padding-bottom: 4rem; }}
textarea::placeholder, input::placeholder {{ opacity: 0.45 !important; }}
[data-testid="stChatInputSubmitButton"]:not(:disabled) {{ background: {RED}; color: white; }}
[data-testid="stTabs"] [role="tablist"] {{ gap: 0; padding-top: 12px; overflow: visible !important; }}
[data-testid="stTabs"] [role="tab"] {{ padding: 0 0.9rem; transition: transform 0.25s ease-out; transform-origin: bottom center; }}
[data-testid="stTabs"] [role="tab"]:hover {{ transform: scale(1.3) !important; }}
[data-testid="stTabs"] [role="tab"]:hover + [role="tab"],
[data-testid="stTabs"] [role="tab"]:has(+ [role="tab"]:hover) {{ transform: scale(1.12) !important; }}
[data-testid="stWidgetLabel"] * {{ transition: color 0.2s ease; }}
[data-testid="stMultiSelect"]:focus-within [data-testid="stWidgetLabel"] * {{ color: {RED} !important; }}
</style>
<div class="footer">Created by Naga Hema Ramishetty</div>
""", unsafe_allow_html=True)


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
jobs["company"] = jobs.company.str.title()
companies["company"] = companies.company.str.title()

st.title("Job Market Intelligence")
st.caption("Data roles at 17 tech companies, refreshed daily")

c1, c2, c3 = st.columns(3)
c1.metric("Active postings tracked", f"{active:,}")
c2.metric("Data roles", len(jobs))
c3.metric("Companies hiring for data", jobs.company.nunique())

tab_jobs, tab_skills, tab_trends, tab_cos, tab_ask, tab_about = st.tabs(["Jobs", "Skills", "Trends", "Companies", "Ask", "About"])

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
    role = st.pills("Role", sorted(skills.role_category.unique()), default="All Data Roles") or "All Data Roles"
    top = skills[skills.role_category == role].nlargest(15, "pct")
    st.caption(f"Share of {top.total_jobs.iloc[0]} postings that mention each skill")
    chart = alt.Chart(top).mark_bar(color=RED).encode(
        x=alt.X("pct:Q", title="% of postings"),
        y=alt.Y("skill:N", sort="-x", title=None),
        tooltip=["skill", "category", "jobs_mentioning"],
    )
    st.altair_chart(chart, width="stretch")

with tab_trends:
    st.caption(f"All 17 companies, tracked together since {trends.ingest_date.min():%b %d}. "
               "Days with no pipeline run are skipped.")

    st.subheader("Open jobs")
    line = alt.Chart(trends).mark_line(color=RED, point=alt.OverlayMarkDef(color=RED)).encode(
        x=alt.X("day:O", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("open_jobs:Q", title=None, scale=alt.Scale(zero=False)),
        tooltip=["day", "open_jobs"],
    )
    st.altair_chart(line, width="stretch")

    st.subheader("New jobs since the previous run")
    bars = alt.Chart(trends.iloc[1:]).mark_bar(color=RED).encode(
        x=alt.X("day:O", sort=None, title=None, axis=alt.Axis(labelAngle=0)),
        y=alt.Y("new_jobs:Q", title=None),
        tooltip=["day", "new_jobs"],
    )
    st.altair_chart(bars, width="stretch")

with tab_cos:
    per_co = jobs.groupby("company").size().rename("data_roles").reset_index()
    table = (
        companies.merge(per_co, on="company", how="left")
        .fillna({"data_roles": 0})
        .astype({"data_roles": int})
        [["company", "active_jobs", "data_roles", "closed_jobs", "tracking_since"]]
        .rename(columns={
            "company": "Company",
            "active_jobs": "Open jobs",
            "data_roles": "Data roles",
            "closed_jobs": "Closed jobs",
            "tracking_since": "Tracking since",
        })
    )
    st.dataframe(table, hide_index=True, width="stretch")

with tab_ask:
    st.caption("Ask open-ended questions about the postings. "
               "For exact filters (a specific skill, company or level), the Jobs tab is more reliable.")
    q = st.chat_input("Which jobs involve building recommendation systems?")
    if q:
        st.session_state.question = q

    question = st.session_state.get("question")
    if question:
        st.markdown(f"**You asked:** {question}")
        with st.spinner("Searching postings and asking the local LLM..."):
            answer, hits = cached_ask(question)
        st.markdown(answer)
        st.markdown("**Sources**")
        for i, (_, title, company, location, level, url, sim) in enumerate(hits, 1):
            st.markdown(f"[{i}] [{title}]({url}) · {company} · {location} · match {sim:.2f}")

with tab_about:
    left, right = st.columns([2, 1], gap="large")

    with left:
        st.subheader("What this is")
        st.markdown(
            "A live view of the data job market at 17 tech companies. Every morning a pipeline pulls "
            "fresh postings, cleans them, uses an LLM to pick out the skills each job asks for, and "
            "turns it all into the tables and charts here. The Ask tab lets you search the postings "
            "in plain English."
        )

        st.subheader("How it works")
        st.markdown("""
1. **Ingest:** Python pulls postings from the Greenhouse and Lever job board APIs every day
2. **Load:** raw JSON lands in a Postgres bronze layer, with content hashing so reruns never duplicate data
3. **Transform:** dbt builds clean silver and gold tables, with 38 data tests on every run
4. **Enrich:** a local LLM (Llama 3.2 via Ollama) extracts skills, filtered through a curated skill dictionary
5. **Search:** postings are embedded and stored in pgvector for semantic search and RAG
6. **Serve:** this Streamlit app reads only the gold tables
""")

        st.subheader("Built with")
        st.markdown("Python · SQL · PostgreSQL · pgvector · dbt · Ollama · Streamlit · Altair · launchd · Git")
        st.caption("Started on Snowflake, then migrated to Postgres so the whole thing runs at zero cost.")

    with right:
        st.subheader("About me")
        st.markdown(
            "I'm **Naga Hema Ramishetty**, an MS Computer Science (Data Science) grad from UNC Charlotte. "
            "I built this to learn data engineering end to end, from raw APIs to a deployed AI app. "
            "I'm currently open to data roles."
        )
        st.markdown(
            "[Email](mailto:nagahemaramishetty2@gmail.com)  \n"
            "[LinkedIn](www.linkedin.com/in/nagaramishetty)  \n"
            "[Source code on GitHub](https://github.com/nagahemaramishetty/job-market-intelligence-platform)"
        )