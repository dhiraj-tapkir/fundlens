"""Build FundLens Grafana dashboards in Python, save them as JSON, and deploy via the Grafana API."""
import json
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

PG = "grafana-postgresql-datasource"
STAT = {"fieldConfig": {"defaults": {"color": {"mode": "fixed", "fixedColor": "green"}}}}
HBAR = {"options": {"orientation": "horizontal", "showValue": "always"}}


def panel(kind, title, sql, x, y, w, h, **extra):
    return {
        "type": kind,
        "title": title,
        "datasource": {"type": PG, "uid": "FUNDLENS_DS"},
        "gridPos": {"x": x, "y": y, "w": w, "h": h},
        "targets": [{"refId": "A", "rawSql": sql, "format": "table", "rawQuery": True, "editorMode": "code"}],
        **extra,
    }




MEDIAN_GAP = "select round((100 * percentile_cont(0.5) within group (order by annual_cost_gap))::numeric, 2) as median_gap_pct from serving.cost_gap"
PAIRS = "select count(*) as pairs from serving.cost_gap"
BY_CATEGORY = """select regexp_replace(category, '^.*- ', '') as category,
  round((100 * percentile_cont(0.5) within group (order by annual_cost_gap))::numeric, 2) as gap_pct
from serving.cost_gap group by category having count(*) >= 10 order by gap_pct desc limit 15"""
PERSISTENCE = """select 'Q' || quartile as this_year,
  max(pct_of_row) filter (where next_quartile = 1) as next_q1,
  max(pct_of_row) filter (where next_quartile = 2) as next_q2,
  max(pct_of_row) filter (where next_quartile = 3) as next_q3,
  max(pct_of_row) filter (where next_quartile = 4) as next_q4
from serving.rank_persistence group by quartile order by quartile"""
DRAWDOWNS = """select d.scheme_name, regexp_replace(d.category, '^.*- ', '') as category,
  round((100 * r.drawdown)::numeric, 1) as drawdown_pct,
  round((100 * r.return_1y)::numeric, 1) as return_1y_pct,
  round((100 * r.vol_1y)::numeric, 1) as vol_1y_pct
from serving.risk_latest r join serving.dim_scheme d using (scheme_code)
where r.nav_date > current_date - 10 order by r.drawdown limit 15"""


def market_pulse():
    return {
        "uid": "fundlens-market-pulse",
        "title": "FundLens - Market Pulse",
        "tags": ["fundlens"],
        "schemaVersion": 39,
        "panels": [
            panel("stat", "Median yearly cost of a Regular plan (%)", MEDIAN_GAP, 0, 0, 6, 5, **STAT),
            panel("stat", "Direct/Regular pairs measured", PAIRS, 6, 0, 6, 5, **STAT),
            panel("table", "Skill or luck: next year's quartile (% of funds)", PERSISTENCE, 12, 0, 12, 9),
            panel("barchart", "Cost of Regular vs Direct by category (median %)", BY_CATEGORY, 0, 5, 12, 12, **HBAR),
            panel("table", "Deepest current drawdowns (Direct growth)", DRAWDOWNS, 12, 9, 12, 12),
        ],
    }


LAST_STATUS = "select status from serving.pipeline_runs order by run_at desc limit 1"
HOURS_SINCE_OK = """select round((extract(epoch from now() - max(run_at)) / 3600)::numeric, 1) as hours
from serving.pipeline_runs where status = 'success'"""
LATEST_NAV = "select max(nav_date)::text as latest_nav_date from serving.risk_latest"
ROWS_PER_RUN = """select run_at as time, rows_appended from serving.pipeline_runs
where $__timeFilter(run_at) order by run_at"""
DBT_TIME = """select run_at as time, dbt_seconds from serving.pipeline_runs
where $__timeFilter(run_at) order by run_at"""
RECENT_RUNS = """select run_at, source, status, load_start, load_end, rows_appended,
  models_built, tests_passed, tests_failed, dbt_seconds
from serving.pipeline_runs order by run_at desc limit 20"""


def pipeline_ops():
    return {
        "uid": "fundlens-pipeline-ops",
        "title": "FundLens - Pipeline Ops",
        "tags": ["fundlens"],
        "schemaVersion": 39,
        "time": {"from": "now-30d", "to": "now"},
        "panels": [
            panel("stat", "Last run status", LAST_STATUS, 0, 0, 6, 5),
            panel("stat", "Hours since last successful run", HOURS_SINCE_OK, 6, 0, 6, 5),
            panel("stat", "Latest NAV date in the warehouse", LATEST_NAV, 12, 0, 12, 5),
            panel("timeseries", "Rows appended per run", ROWS_PER_RUN, 0, 5, 12, 9),
            panel("timeseries", "dbt build time per run (seconds)", DBT_TIME, 12, 5, 12, 9),
            panel("table", "Recent runs", RECENT_RUNS, 0, 14, 24, 9),
        ],
    }


def main():
    load_dotenv(".env")
    base = os.environ["GRAFANA_URL"].rstrip("/")
    headers = {"Authorization": f"Bearer {os.environ['GRAFANA_TOKEN']}"}
    sources = requests.get(f"{base}/api/datasources", headers=headers, timeout=30).json()
    uid = next(s["uid"] for s in sources if s["type"] == PG)

    for dash in [market_pulse(), pipeline_ops()]:
        text = json.dumps(dash, indent=2)
        Path(f"grafana/dashboards/{dash['uid']}.json").write_text(text + "\n")
        payload = {"dashboard": json.loads(text.replace("FUNDLENS_DS", uid)), "overwrite": True}
        resp = requests.post(f"{base}/api/dashboards/db", headers=headers, json=payload, timeout=30)
        resp.raise_for_status()
        print(f"deployed {dash['title']}: {base}{resp.json()['url']}")


if __name__ == "__main__":
    main()
