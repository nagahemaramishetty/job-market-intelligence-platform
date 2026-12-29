#!/bin/bash
set -euo pipefail

cd "$(dirname "$0")/.."
source .venv/bin/activate
set -a; source .env; set +a

mkdir -p logs
exec >> "logs/pipeline_$(date +%F).log" 2>&1
echo "=== started $(date) ==="

if ! curl -s localhost:11434 > /dev/null; then
  open -a Ollama
  sleep 15
fi

python ingestion/fetch_jobs.py
python -m warehouse.load_bronze_pg
(cd job_market && dbt build)
python -m ai.enrich_skills
python -m ai.embed_jobs
(cd job_market && dbt build)

echo "=== finished $(date) ==="