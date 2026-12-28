"""Record one pipeline run (load summary + dbt results) in Neon for the ops dashboard."""
import json
import os
from datetime import datetime, timezone
from pathlib import Path

import duckdb
from dotenv import load_dotenv


def main():
    load_dotenv(".env")
    load_file = Path("data/last_load.json")
    load = json.loads(load_file.read_text()) if load_file.exists() else {}
    results_file = Path("transform/target/run_results.json")
    results = json.loads(results_file.read_text()) if results_file.exists() else {"results": [], "elapsed_time": 0}

    kinds = [(r["unique_id"].split(".")[0], r["status"]) for r in results["results"]]
    tests_failed = sum(k == "test" and s in ("fail", "error") for k, s in kinds)
    row = {
        "run_id": os.environ.get("GITHUB_RUN_ID", datetime.now(timezone.utc).strftime("local-%Y%m%d%H%M%S")),
        "source": "github" if os.environ.get("GITHUB_ACTIONS") else "local",
        "load_start": load.get("start"),
        "load_end": load.get("end"),
        "rows_appended": load.get("rows"),
        "models_built": sum(k == "model" and s == "success" for k, s in kinds),
        "tests_passed": sum(k == "test" and s == "pass" for k, s in kinds),
        "tests_failed": tests_failed,
        "dbt_seconds": round(results["elapsed_time"], 1),
        "status": "success" if kinds and not any(s in ("error", "fail") for _, s in kinds) else "failed",
    }

    con = duckdb.connect()
    con.sql("install postgres; load postgres")
    con.sql(f"attach '{os.environ['NEON_DATABASE_URL']}' as neon (type postgres)")
    con.sql("""create table if not exists neon.serving.pipeline_runs (
        run_id varchar, run_at timestamptz, source varchar, load_start date, load_end date,
        rows_appended bigint, models_built integer, tests_passed integer, tests_failed integer,
        dbt_seconds double, status varchar)""")
    con.execute("""insert into neon.serving.pipeline_runs values
        ($run_id, now(), $source, $load_start, $load_end, $rows_appended,
         $models_built, $tests_passed, $tests_failed, $dbt_seconds, $status)""", row)
    print("logged run:", row)


if __name__ == "__main__":
    main()
