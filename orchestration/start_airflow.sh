#!/usr/bin/env bash
# Start a local Airflow (standalone) for the FundLens DAG.
# Secrets are loaded from .env into Airflow's process environment, so tasks inherit them:
# nothing secret is written into DAG code or shown in the Airflow UI.
set -euo pipefail
REPO="$(cd "$(dirname "$0")/.." && pwd)"
export AIRFLOW_HOME="$HOME/airflow"
export PATH="$AIRFLOW_HOME/.venv/bin:$PATH"   # standalone starts its parts as `airflow <part>`
export AIRFLOW__CORE__DAGS_FOLDER="$REPO/orchestration/dags"
export AIRFLOW__CORE__LOAD_EXAMPLES=False
export FUNDLENS_REPO="$REPO"
export FUNDLENS_WAREHOUSE="$REPO/data/warehouse.duckdb"   # absolute: Cosmos runs dbt from a temp copy

# Cosmos builds its task list from this manifest instead of running dbt (and reaching Neon) on every DAG parse
(cd "$REPO" && uv run --no-sync dbt parse --project-dir "$REPO/transform" --profiles-dir "$REPO/transform" --quiet)

exec uv run --no-project --env-file "$REPO/.env" -- "$AIRFLOW_HOME/.venv/bin/airflow" standalone
