# FundLens

A survivorship-bias-free analytics lakehouse for every Indian mutual fund scheme, built from AMFI's free daily NAV data.

## The headline finding

Every Indian mutual fund scheme has a Direct plan and a Regular plan that hold the **same portfolio**. The only difference is the distributor commission paid by the Regular plan. That makes each pair a natural experiment: any gap between the two NAVs is pure cost.

FundLens pairs **Direct and Regular growth plans** (93% of Direct growth plans matched one-to-one) and measures the yearly gap between them from real NAVs since January 2013:

| | Annual cost of Regular vs Direct |
|---|---|
| Median across all pairs | **RESULT_MEDIAN** |
| Middle half of pairs | RESULT_IQR |
| Cheapest category (Liquid) | RESULT_LIQUID |
| Costliest equity category | RESULT_EQUITY |

On ₹10 lakh held for 20 years in an equity fund, a gap of about 0.8% a year adds up to roughly ₹13 to 15 lakh.

_Numbers are placeholders until the full 2013 to 2026 backfill is complete._

## How it works

```
AMFI NAV history report (text, 30-day windows, 2013 to today)
   |  dlt pipeline: parse, merge on (scheme_code, nav_date), idempotent reruns
   v
BRONZE  DuckLake: Parquet files + catalog in Neon Postgres (snapshots, time travel)
   |  dbt on DuckDB
   v
SILVER  stg_nav: typed, deduplicated, plan and option conformed (tested)
   v
GOLD    fct_nav_daily (daily returns, gap flags), int_plan_pairs, mart_plan_cost_gap
```

## Engineering highlights

- **Defensive parsing.** A data row must match `^[0-9]+;`. A looser rule broke on the fund house "360 ONE Mutual Fund", which starts with a digit. Rows with the wrong field count fail loudly.
- **Idempotent loads.** Reloading the same dates leaves exactly the same rows (proven: 44,016 rows before and after a rerun).
- **Row counts reconcile** across the shell, DuckDB, the Python parser and the lakehouse.
- **Survivorship-bias-free.** Closed and merged schemes stay in the history.
- **Look-ahead bias spotted.** AMFI's history report shows each scheme's current name on past dates; see `docs/data-notes.md`.
- **Version pinning with reasons.** DuckDB 1.5 (dlt's DuckLake destination is not yet DuckDB 2.0 compatible) and dbt Core v1.
- **Tests.** pytest for the parser, dbt tests for uniqueness, nulls and accepted values.

## Run it

```bash
uv sync
cp .env.example .env   # add your Neon connection string
uv run python -m ingestion.amfi_pipeline --start 2013-01-01 --end 2013-12-31
uv run --env-file .env dbt build --project-dir transform --profiles-dir transform
uv run pytest
```
