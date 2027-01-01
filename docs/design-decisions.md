# FundLens design decisions

Each entry: what was decided, what else was considered, why, and what it costs. Numbers are from the project itself.

## 1. DuckDB + DuckLake as the lakehouse
- **Decided:** DuckDB as the engine, DuckLake as the table format (catalog in Postgres, Parquet files in object storage).
- **Considered:** a plain Postgres warehouse; Snowflake or BigQuery free tiers; Iceberg or Delta.
- **Why:** 32 million NAV rows fit a single-node engine; DuckLake gives snapshots and ACID appends with a SQL catalog instead of a metadata-file tree; everything stays free and runs on a laptop.
- **Costs:** single-writer; a young format (a catalog version change on 20 Dec needed a rebuild); fewer tools understand DuckLake than Iceberg.

## 2. Neon for both the catalog and the files (free tier, no card)
- **Decided:** DuckLake catalog in Neon Postgres, data in Neon Object Storage (S3-compatible, path-style).
- **Considered:** Cloudflare R2 (cheaper egress, needs a card); local files only.
- **Why:** one provider, zero cost, no card, and the same Postgres also serves the dashboard.
- **Costs:** a shared 5 GB monthly transfer allowance. It ran out on 29 Dec after backfills and full refreshes, taking the lake and Grafana offline until it reset. Rule since then: incremental builds, and view-based fixes instead of full rebuilds.

## 3. Append-only bronze, newest load wins in staging
- **Decided:** every load appends to `bronze.nav_history`; duplicates are resolved in `stg_nav` with `arg_max(nav, _dlt_load_id)`.
- **Considered:** merge/upsert into bronze.
- **Why:** bronze stays an exact, replayable record of what AMFI published and when; a re-run or overlapping window can never overwrite history; reloads are safe.
- **Costs:** bronze grows with duplicates (the 28 Dec window was loaded twice); staging must de-duplicate, and a uniqueness test guards it.

## 4. Land locally with dlt, then publish to the lake
- **Decided:** dlt writes to a local landing DuckDB; a separate step appends to bronze in one statement.
- **Considered:** dlt writing straight to the DuckLake destination.
- **Why:** the append is a single `insert ... by name`, so a failure writes nothing (the failed 29 Dec publishes left bronze unchanged); it also avoided a DuckDB 2.0 incompatibility in dlt's DuckLake destination.
- **Costs:** one extra local file and step; the landing database is attached under an alias (`lz`) to avoid a catalog/schema name clash.

## 5. Narrow incremental fact + scheme dimension
- **Decided:** `stg_nav` holds only (scheme_code, nav_date, nav, load_id); descriptive attributes live once per scheme in `dim_scheme`. Both are incremental.
- **Considered:** one wide staging table with every attribute on every row.
- **Why:** window functions and `arg_max` over 32 million wide rows ran out of memory three times on a 7.8 GB machine; the star schema fixed it and cut an incremental build to about 13 seconds.
- **Costs:** every attribute lookup is a join; incremental models need care when logic changes (see decision 8).

## 6. Detect NAV rebases and use split-adjusted NAV
- **Decided:** a day where NAV jumps by a factor below 0.5 or above 2 is treated as a rebase (unit split, face-value change), and `adj_nav` chains the ratios out with a running sum of logs.
- **Considered:** using raw NAV; a hand-maintained list of corporate actions.
- **Why:** ETF unit splits and liquid-fund face-value changes showed up as fake 90% to 99% drawdowns. The rule found 566 rebase days across 546 schemes with no list to maintain; the Nifty 50 index fund control case (-38.4% on 23 Mar 2020) was unchanged.
- **Costs:** a genuine one-day move beyond the thresholds would be smoothed away; daily returns on rebase days are set to NULL rather than guessed.

## 7. Measure cost as the Direct vs Regular gap of the same portfolio
- **Decided:** pair each Direct growth plan one-to-one with its Regular twin (same AMC and base name), require a year of overlapping history, and report the annualised NAV gap as a median and interquartile range. Category figures need at least 10 pairs.
- **Considered:** published expense ratios (TER).
- **Why:** both plans hold the same portfolio, so the gap is the real, realised cost, computed from free data; the median resists outliers. 93% of Direct growth plans matched one-to-one.
- **Costs:** unmatched plans are left out; a handful of pairs cannot support a category figure (a 2-pair category topped the list until the minimum applied).

## 8. Map AMFI category labels with a reviewed seed, applied through a view
- **Decided:** `category_map.csv` maps 112 AMFI labels to 67 SEBI categories plus an asset class; a script drafts it, a person reviews it; `int_scheme` applies it as a view; a test fails on any unmapped label.
- **Considered:** regex clean-up in SQL; rebuilding the incremental `dim_scheme` with the mapping inside.
- **Why:** pre-2018 names and "Scheme" vs "Schemes" had split 26 categories, so a published headline (sectoral funds costliest at 1.57%) described half a category. Regex cannot know that "Floating Rate" is "Floater Fund". A view corrects all history with zero transfer, where a rebuild would have cost about 2 GB.
- **Costs:** the seed needs a human when AMFI invents a label (the failing test forces that); pre-2018 duration categories are kept as "Legacy" rather than merged, because their rules differ.

## 9. Small serving tables in Postgres, swapped in one transaction
- **Decided:** publish five small tables to a `serving` schema; Grafana reads them through a read-only role; each run builds `<name>__new` tables, then renames all of them in one transaction.
- **Considered:** Grafana reading the lake directly; drop-and-recreate per table.
- **Why:** Grafana speaks Postgres, not DuckLake; tiny tables keep dashboards fast and transfer low; drop-then-create left the dashboard with a missing table when one build failed on 1 Jan, which build-then-swap prevents (drilled with a broken query).
- **Costs:** the dashboard is as fresh as the last nightly run, not live.

## 10. GitHub Actions for the nightly run, with a cached warehouse
- **Decided:** a weekday cron workflow runs load, dbt, publish and logging; the DuckDB warehouse is restored from the Actions cache so each run is incremental.
- **Considered:** Airflow or Dagster on a server; a full rebuild every night.
- **Why:** no server to run or pay for; the first cloud run took 4m21s, and later runs only process new loads.
- **Costs:** a cron job, not a scheduler with retries per task, backfills and a task-level view (decision 15 adds these for on-demand runs); an evicted cache means one full rebuild (about 1 GB of transfer).

## 11. A GitHub App for the bot, not a personal token
- **Decided:** fundlens-bot is a GitHub App installed on this repository only, with read/write on actions, code, issues and pull requests; each job mints a one-hour token from its private key.
- **Considered:** a personal access token; the default `GITHUB_TOKEN`.
- **Why:** a personal token acts as me on every repository and never expires by itself; `GITHUB_TOKEN` cannot trigger other workflows, so a release PR opened with it would never run the required checks and could never merge.
- **Costs:** a private key to guard (stored only as an encrypted secret; the downloaded copy was deleted) and a little setup per workflow.

## 12. Auto-merge dependency updates only on evidence
- **Decided:** Dependabot's minor and patch updates merge themselves once the required check passes; majors wait for a person. The required check includes an end-to-end smoke test: dlt loads a trimmed real AMFI month and dbt builds and tests every model, with no network or secrets.
- **Considered:** merging every update by hand; auto-merging on parser tests alone.
- **Why:** the first check (parser tests and `dbt parse`) would have passed a dlt release that broke loading. The smoke test runs in about 6 seconds and was drilled against a deliberately broken model. Major bumps were reviewed from release notes; an unexpected new package (meteorjson) was traced to dlt and confirmed hash-pinned from PyPI before accepting it.
- **Costs:** a fixture to keep realistic; a green smoke test proves the plumbing, not the analysis.

## 13. Keep the database password out of connection strings
- **Decided:** `NEON_DATABASE_URL` holds no password; libpq reads it from `PGPASSWORD`. Commands touching Neon pipe their output through a redaction filter.
- **Considered:** the standard single URL with the password inside.
- **Why:** connection errors print the full URL. The password leaked into a chat transcript three times (a `dbt debug` dump, a DuckDB attach error, a search that included `.env`) and was rotated each time. After the split, a forced connection error contains no password (tested).
- **Costs:** two secrets instead of one, and one more thing to explain to a new contributor.

## 14. Test "skill or luck" with quartile persistence and a chi-square
- **Decided:** rank Direct growth funds within their category each year, then tabulate where each quartile lands the next year (7,743 transitions) and test against independence.
- **Considered:** reporting only top-fund returns; regression on past returns.
- **Why:** the table is easy to read, and the chi-square (397.4 on 9 degrees of freedom, against 27.88 for p < 0.001) shows ranks persist more than luck allows, while 65% of top-quartile funds still leave the top quartile a year later.
- **Costs:** persistence is not proof of skill; shared style and persistently high costs can produce the same pattern, and the README says so.

## 15. Airflow + Cosmos on demand, next to GitHub Actions
- **Decided:** a local Airflow DAG (`orchestration/`) with Cosmos rendering each dbt model and its tests as tasks, from the dbt manifest. No schedule: it runs on demand with optional `start`/`end` dates, one task at a time.
- **Considered:** moving the nightly run to Airflow; running `dbt build` as a single Airflow task.
- **Why:** per-model status, logs, durations and retries, and `upstream_failed` holds back publishing when any step fails (the first run did exactly that). Rendering from the manifest means parsing the DAG never starts dbt or touches Neon. Keeping Actions as the only scheduler avoids two runs publishing at once.
- **Costs:** DuckDB allows one writer, so tasks run serially; every model is a separate dbt process that re-attaches the lake (about 3 minutes against under a minute for one incremental `dbt build`); Airflow runs only while the laptop does.
- **What broke first:** two relative paths. `profiles.yml` pointed at `data/warehouse.duckdb` relative to the working folder, so dbt inside Cosmos's temporary project copy would have silently built an empty new warehouse (now an absolute path from `FUNDLENS_WAREHOUSE`). And parsing with a relative `--project-dir` saved a relative root path into the manifest, so the seed could not find its CSV (caught by the first run's logs; now parsed with an absolute path).

## What I would do differently
- Budget data transfer from day one: backfills and full refreshes used up a month's free allowance in a week.
- Build the smoke test, build-then-swap publishing and the category mapping at the start, not after problems exposed them.
- Keep secrets out of connection strings before the first connection, not after the first leak.
