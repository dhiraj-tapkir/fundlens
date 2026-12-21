# FundLens

A survivorship-bias-free analytics lakehouse for every Indian mutual fund scheme, built from AMFI's free daily NAV data.

## The headline finding

Every Indian mutual fund scheme has a Direct plan and a Regular plan that hold the **same portfolio**. The only difference is the distributor commission paid by the Regular plan. That makes each pair a natural experiment: any gap between the two NAVs is pure cost.

FundLens pairs **Direct and Regular growth plans** (93% of Direct growth plans matched one-to-one) and measures the yearly gap between them from real NAVs since January 2013:

| | Annual cost of Regular vs Direct |
|---|---|
| Median across all pairs | **0.72% a year** |
| Middle half of pairs | 0.44% to 1.19% |
| Cheapest category (Liquid) | 0.10% |
| Costliest equity category | 1.57% (sectoral funds) |

At the median gap, ₹10 lakh invested for 20 years at 12% ends about **₹12.9 lakh lower** in the Regular plan. At the 1.5% gap typical of small-cap and sectoral funds, it ends about **₹25 lakh lower**.

_Based on 31.7 million NAV rows from January 2013 to December 2026, and 1,572 pairs with at least a year of overlapping history._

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

## Risk metrics

`mart_rolling_risk` tracks every Direct growth plan daily with SQL window frames:

- **1-year rolling return**, using a `RANGE` frame over the last 365 days, so weekends and holidays are handled correctly.
- **Annualised volatility**, using a `ROWS` frame over the last 252 trading days (multiplied by the square root of 252).
- **Drawdown**, using a running maximum from the first NAV.

**Validated against history:** the UTI Nifty 50 Index Fund's worst drawdown comes out as **-38.4% on 23 March 2020**, the exact COVID market bottom. A singular dbt test checks that every drawdown stays between 0 and -100%.

## Roadmap

- Year-by-year cost gap, to show the effect of SEBI's expense ratio reforms
- Category mapping across SEBI's 2018 recategorisation, then a rank persistence (skill vs luck) study
- Lake data in free cloud storage plus a daily GitHub Actions refresh
- Grafana dashboards for pipeline health and market pulse
- An interactive web app (React, D3, DuckDB-WASM)

## Skill or luck? Quartile persistence

Every Direct growth fund is ranked within its category each calendar year (2014 to 2025, categories with at least 8 funds, 6,630 year-to-year transitions). Rows are this year's quartile, columns next year's (% of row):

| This year | Next Q1 | Q2 | Q3 | Q4 |
|---|---|---|---|---|
| **Q1 (top)** | **36.1** | 27.2 | 18.0 | 18.7 |
| Q2 | 27.9 | 29.5 | 26.9 | 15.8 |
| Q3 | 19.4 | 27.3 | 30.8 | 22.5 |
| **Q4 (bottom)** | 21.9 | 18.5 | 23.2 | **36.4** |

- Pure luck would put 25% in every cell. A chi-square test gives **382.1 (9 degrees of freedom)**, far above the 27.88 needed for p < 0.001, so rankings do persist.
- But **64% of top-quartile funds leave the top quartile the next year**, and nearly 1 in 5 drop to the bottom.
- Persistence is not proof of manager skill: shared investment style within a category, and persistently high costs at the bottom, can produce the same pattern.

Built with `RANK`, `PERCENT_RANK`, `NTILE(4)` and `LEAD` in `mart_category_ranks` and `mart_rank_persistence`.
