# FundLens

A survivorship-bias-free analytics lakehouse for every Indian mutual fund scheme, built from AMFI's free daily NAV data.

## The headline finding

Every Indian mutual fund scheme has a Direct plan and a Regular plan that hold the **same portfolio**. The only difference is the distributor commission paid by the Regular plan. That makes each pair a natural experiment: any gap between the two NAVs is pure cost.

FundLens pairs **Direct and Regular growth plans** (93% of Direct growth plans matched one-to-one) and measures the yearly gap between them from real NAVs since January 2013:

| | Annual cost of Regular vs Direct |
|---|---|
| Median across all pairs | **0.72% a year** |
| Middle half of pairs | 0.44% to 1.19% |
| Cheapest category (Overnight) | 0.09% |
| Costliest equity category | 1.49% (small cap funds) |

At the median gap, ₹10 lakh invested for 20 years at 12% ends about **₹12.9 lakh lower** in the Regular plan. At the 1.5% gap typical of small-cap and multi-cap funds, it ends about **₹25 lakh lower**.

_Based on 31.8 million NAV rows from January 2013 to December 2026, and 1,574 pairs with at least a year of overlapping history (as of 1 January 2027)._

_Restated 1 January 2027: AMFI uses several labels for one category (pre-2018 names, "Scheme" vs "Schemes"), which had split 26 categories. A reviewed mapping (112 labels to 67 SEBI categories) now groups them. The costliest category was previously reported as sectoral funds at 1.57%, a partial group; Sectoral/Thematic as a whole is 1.35% across 233 pairs. The overall median did not change._

## Skill or luck? Quartile persistence

Every Direct growth fund is ranked within its category each calendar year (2014 to 2025, categories with at least 8 funds, 7,743 year-to-year transitions). Rows are this year's quartile, columns next year's (% of row):

| This year | Next Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|
| **Q1 (top)** | **35.2** | 26.1 | 19.3 | 19.3 |
| Q2 | 27.6 | 29.8 | 26.1 | 16.5 |
| Q3 | 20.4 | 27.6 | 29.7 | 22.4 |
| **Q4 (bottom)** | 20.5 | 18.7 | 24.1 | **36.6** |

- Pure luck would put 25% in every cell. A chi-square test gives **397.4 (9 degrees of freedom)**, far above the 27.88 needed for p < 0.001, so rankings do persist.
- But **65% of top-quartile funds leave the top quartile the next year**, and nearly 1 in 5 drop to the bottom.
- Persistence is not proof of manager skill: shared investment style within a category, and persistently high costs at the bottom, can produce the same pattern.

Built with `RANK`, `PERCENT_RANK`, `NTILE(4)` and `LEAD` in `mart_category_ranks` and `mart_rank_persistence`.

_Restated on 28 Dec 2026: rankings now use split-adjusted NAVs (see Engineering highlights), which moved the diagonal from 36.1 and 36.4 to 36.4 and 36.7, and the chi-square from 382.1 to 394.7._

## Risk metrics

`mart_rolling_risk` tracks every Direct growth plan daily with SQL window frames:

- **1-year rolling return**, using a `RANGE` frame over the last 365 days, so weekends and holidays are handled correctly.
- **Annualised volatility**, using a `ROWS` frame over the last 252 trading days (multiplied by the square root of 252).
- **Drawdown**, using a running maximum from the first NAV.

**Validated against history:** the UTI Nifty 50 Index Fund's worst drawdown comes out as **-38.4% on 23 March 2020**, the exact COVID market bottom. A singular dbt test checks that every drawdown stays between 0 and -100%.

## How it works

```
AMFI NAV history report (text, date windows)
   |  dlt: parse into a local landing DuckDB, then append to bronze
   v
BRONZE  DuckLake: Parquet in Neon Object Storage, catalog in Neon Postgres (append-only)
   |  dbt on DuckDB, incremental (only new loads are read)
   v
SILVER  stg_nav (narrow fact, newest load wins) + dim_scheme (one row per scheme)
   v
GOLD    fct_nav_daily (split-adjusted NAV) + marts: cost gap, risk, rankings, persistence
   |  serving schema in Neon Postgres (SELECT-only role)
   v
Grafana Cloud dashboards   |   GitHub Actions: weekday refresh with a cached warehouse
```

## Engineering highlights

Every major choice, with the alternatives and the trade-offs, is written up in [docs/design-decisions.md](docs/design-decisions.md).

- **Defensive parsing.** A data row must match `^[0-9]+;`. A looser rule broke on the fund house "360 ONE Mutual Fund", which starts with a digit. Rows with the wrong field count fail loudly.
- **Idempotent loads.** Reloading the same dates leaves exactly the same rows (proven: 44,016 rows before and after a rerun).
- **Row counts reconcile** across the shell, DuckDB, the Python parser and the lakehouse.
- **Survivorship-bias-free.** Closed and merged schemes stay in the history.
- **Look-ahead bias spotted.** AMFI's history report shows each scheme's current name on past dates; see `docs/data-notes.md`.
- **Version pinning with reasons.** DuckDB 1.5 (dlt's DuckLake destination is not yet DuckDB 2.0 compatible) and dbt Core v1.
- **Tests.** pytest for the parser, dbt tests for uniqueness, nulls and accepted values.
- **Split-adjusted NAVs.** 566 one-day NAV rebases (ETF unit splits, face-value changes, bad prints) are detected and corrected with a running log-sum window, so a 1:10 split is not a -90% crash.
- **Cloud lakehouse.** Parquet in Neon Object Storage (S3 API) with the DuckLake catalog in Neon Postgres, migrated with a byte-exact reconciliation (17 files, 1,060,963,968 bytes).
- **Incremental and memory-safe.** A narrow fact table plus a scheme dimension (star schema) with incremental dbt models: the daily refresh reads only new loads, about 12 seconds instead of over 2 minutes.
- **Least privilege.** Grafana reads through a SELECT-only Postgres role on a small serving schema.

## Live dashboard

![FundLens Market Pulse dashboard in Grafana](docs/images/grafana-market-pulse.png)

Grafana Cloud reads small serving tables in Neon Postgres through a read-only role. They are refreshed every weekday night and swapped in one transaction, so the dashboard never sees a half-updated set. The dashboards themselves are code (`grafana/deploy_dashboards.py`) and redeploy automatically when they change.

## Automation: fundlens-bot

FundLens runs itself. A GitHub App, **fundlens-bot**, and a set of workflows handle the routine work:

| Job | How it works |
|---|---|
| Nightly refresh | Loads the latest AMFI NAVs, builds and tests dbt incrementally from a cached warehouse, publishes the serving tables and logs the run |
| Failure alerts | One issue per outage, a comment on each repeat failure, closed automatically on recovery |
| Pull request checks | Required before merge: parser tests, an end-to-end smoke test (dlt and dbt on a real AMFI sample, no secrets) and `dbt parse`. The bot posts one result comment per PR |
| Dependency updates | Dependabot proposes grouped updates weekly. Minor and patch updates merge themselves only after the required checks pass; major versions wait for review |
| Releases | release-please writes the changelog from Conventional Commits and tags each release |
| Weekly digest | Every Monday: pipeline runs, rows loaded, PRs merged, failed runs, open incidents |
| ChatOps | `/backfill YYYY-MM-DD YYYY-MM-DD` on an issue reloads a date range (maintainers only, validated, at most 31 days) |

| | |
|---|---|
| ![Bot comment with check results on a pull request](docs/images/bot-pr-checks-comment.png) | ![Dependabot update merged automatically after the checks passed](docs/images/bot-dependabot-automerge.png) |
| The bot's check result on every pull request | A Dependabot update that merged itself once the checks passed |
| ![Release notes written by release-please](docs/images/release-v0.3.0.png) | ![Weekly digest issue posted by the bot](docs/images/bot-weekly-digest.png) |
| Release notes generated from commit messages | The Monday digest |

Security: the app is installed on this repository only, secrets live in GitHub's encrypted store, the database password is kept out of connection strings so errors cannot print it, and Grafana uses a read-only role.

## Orchestration: Airflow + Cosmos

GitHub Actions runs the pipeline every weekday night. For manual runs and backfills there is also an Airflow DAG (`orchestration/dags/fundlens_pipeline.py`) in which Cosmos turns every dbt model and its tests into their own tasks, so each step has its own status, duration, log and retry, and a failure stops publishing.

![FundLens DAG in Airflow: every dbt model as its own task](docs/images/airflow-fundlens-graph.png)

The grid shows the first run failing at the seed (later steps held back, nothing published) and the fixed run passing all 17 tasks:

![Airflow grid: a failed run, then the fixed run](docs/images/airflow-fundlens-grid.png)

Run it locally with `./orchestration/start_airflow.sh`, then open http://localhost:8080. Airflow lives in its own environment (`~/airflow`), and the launcher loads secrets into Airflow's process so none appear in DAG code or the UI.

## Run it

```bash
uv sync
cp .env.example .env   # add your Neon connection string
uv run python -m ingestion.amfi_pipeline --start 2013-01-01 --end 2013-12-31
uv run --env-file .env dbt build --project-dir transform --profiles-dir transform
uv run pytest
```

## Roadmap

- Year-by-year cost gap, to show the effect of SEBI's expense ratio reforms
- Persistence split by asset class (categories are now mapped: 112 AMFI labels to 67 SEBI categories)
- Lake data in free cloud storage plus a daily GitHub Actions refresh
- Grafana dashboards for pipeline health and market pulse
- An interactive web app (React, D3, DuckDB-WASM)
