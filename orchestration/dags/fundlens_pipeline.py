"""FundLens as an Airflow DAG: load NAVs, build and test every dbt model as its own task
(Cosmos), then publish the serving tables.

GitHub Actions stays the nightly scheduler; this DAG runs on demand, for manual runs and
backfills with a per-model view and retries. Secrets come from the environment Airflow was
started with (orchestration/start_airflow.sh), never from this file."""
import os
from datetime import datetime, timedelta
from pathlib import Path

from airflow.providers.standard.operators.bash import BashOperator
from airflow.sdk import DAG, Param
from cosmos import DbtTaskGroup, ExecutionConfig, ProfileConfig, ProjectConfig, RenderConfig
from cosmos.constants import LoadMode

REPO = Path(os.environ.get("FUNDLENS_REPO", Path.home() / "fundlens"))
DATE = r"^(\d{4}-\d{2}-\d{2})?$"   # empty, or YYYY-MM-DD

with DAG(
    dag_id="fundlens_pipeline",
    schedule=None,                  # on demand: the nightly run is GitHub Actions
    start_date=datetime(2026, 12, 1),
    catchup=False,
    max_active_runs=1,
    max_active_tasks=1,             # DuckDB allows one writer per file
    default_args={"retries": 1, "retry_delay": timedelta(minutes=2)},
    params={
        "start": Param(None, type=["null", "string"], pattern=DATE, description="First NAV date (YYYY-MM-DD). Empty: 4 days ago."),
        "end": Param(None, type=["null", "string"], pattern=DATE, description="Last NAV date (YYYY-MM-DD). Empty: today."),
    },
    tags=["fundlens"],
) as dag:
    load_navs = BashOperator(
        task_id="load_navs",
        bash_command=(
            f"cd {REPO} && START='{{{{ params.start or '' }}}}' && END='{{{{ params.end or '' }}}}' && "
            "uv run --no-sync python -m ingestion.amfi_pipeline "
            "--start \"${START:-$(date -u -d '4 days ago' +%F)}\" --end \"${END:-$(date -u +%F)}\""
        ),
    )

    dbt = DbtTaskGroup(
        group_id="dbt",
        project_config=ProjectConfig(dbt_project_path=REPO / "transform",
                                     manifest_path=REPO / "transform" / "target" / "manifest.json"),
        profile_config=ProfileConfig(profile_name="fundlens", target_name="dev",
                                     profiles_yml_filepath=REPO / "transform" / "profiles.yml"),
        execution_config=ExecutionConfig(dbt_executable_path=str(REPO / ".venv" / "bin" / "dbt")),
        render_config=RenderConfig(load_method=LoadMode.DBT_MANIFEST),
        operator_args={"install_deps": False},
    )

    publish = BashOperator(
        task_id="publish_serving",
        bash_command=f"cd {REPO} && uv run --no-sync python -m serving.publish_to_neon",
    )

    load_navs >> dbt >> publish
