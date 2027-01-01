"""End-to-end smoke test: dlt lands a real (trimmed) AMFI file into a local DuckDB, then dbt
builds and tests every model on it. No network, no Neon, no secrets.

It catches a dependency update (dlt, DuckDB, dbt) that breaks loading or building, which the
parser tests and `dbt parse` alone would miss."""
import os
import subprocess
from pathlib import Path

import dlt

from ingestion.amfi_pipeline import nav_history

FIXTURE = Path("tests/fixtures/amfi_history_sample.txt")
SECRETS = ["NEON_DATABASE_URL", "PGPASSWORD", "AWS_ACCESS_KEY_ID", "AWS_SECRET_ACCESS_KEY",
           "AWS_ENDPOINT_URL_S3", "AWS_REGION"]


def test_dlt_then_dbt_build_on_fixture(tmp_path):
    db = tmp_path / "smoke.duckdb"
    pipeline = dlt.pipeline(pipeline_name="smoke", destination=dlt.destinations.duckdb(str(db)),
                            dataset_name="bronze", pipelines_dir=str(tmp_path / "dlt"))
    info = pipeline.run(nav_history(None, None, source_file=str(FIXTURE)))
    assert not info.has_failed_jobs

    env = {k: v for k, v in os.environ.items() if k not in SECRETS}
    env["SMOKE_DUCKDB"] = str(db)
    result = subprocess.run(
        ["dbt", "build", "--project-dir", "transform", "--profiles-dir", "transform", "--target", "ci",
         "--vars", "{bronze_database: smoke}", "--target-path", str(tmp_path / "target"),
         "--log-path", str(tmp_path / "logs")],
        capture_output=True, text=True, env=env)
    assert result.returncode == 0, result.stdout[-4000:]
    assert "ERROR=0" in result.stdout
