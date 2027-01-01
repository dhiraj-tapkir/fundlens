"""Load AMFI NAV history into the bronze layer of the DuckLake with dlt."""
import argparse
import json
from datetime import date, datetime, timedelta
from pathlib import Path

import dlt
from ingestion.lake import connect
from dlt.sources.helpers import requests

from ingestion.amfi_parser import parse_history

HISTORY_URL = "https://portal.amfiindia.com/DownloadNAVHistoryReport_Po.aspx"


def date_windows(start, end, days=30):
    """Split [start, end] into back-to-back windows of at most `days` days."""
    lo = start
    while lo <= end:
        hi = min(lo + timedelta(days=days - 1), end)
        yield lo, hi
        lo = hi + timedelta(days=1)


@dlt.resource(
    name="nav_history",
    primary_key=["scheme_code", "nav_date"],
    write_disposition="replace",
)
def nav_history(start, end, source_file=None):
    """Download each window from AMFI and yield parsed NAV rows.

    With source_file, read a saved AMFI history file instead (used by the smoke test)."""
    if source_file:
        yield from parse_history(Path(source_file).read_text(encoding="utf-8"))
        return
    for lo, hi in date_windows(start, end):
        params = {"frmdt": lo.strftime("%d-%b-%Y"), "todt": hi.strftime("%d-%b-%Y")}
        resp = requests.get(HISTORY_URL, params=params, timeout=180)
        resp.raise_for_status()
        resp.encoding = "utf-8"
        print(f"fetched {lo} to {hi}: {len(resp.text) / 1e6:.1f} MB")
        yield from parse_history(resp.text)


def _day(text):
    return datetime.strptime(text, "%Y-%m-%d").date()


def publish_to_lake():
    """Append the rows dlt just landed locally to bronze in the lake."""
    con = connect(read_only=False)
    con.sql("attach 'data/amfi_landing.duckdb' as lz (read_only)")
    n = con.sql("select count(*) from lz.landing.nav_history").fetchall()[0][0]
    con.sql("insert into lake.bronze.nav_history by name select * from lz.landing.nav_history")
    print(f"appended {n} rows to lake.bronze.nav_history")
    return n


def main():
    parser = argparse.ArgumentParser(description="Load AMFI NAV history into bronze.")
    parser.add_argument("--start", type=_day, required=True, help="first day, YYYY-MM-DD")
    parser.add_argument("--end", type=_day, default=date.today(), help="last day, YYYY-MM-DD")
    args = parser.parse_args()

    pipeline = dlt.pipeline(
        pipeline_name="amfi_landing",
        destination=dlt.destinations.duckdb("data/amfi_landing.duckdb"),
        dataset_name="landing",
    )
    print(pipeline.run(nav_history(args.start, args.end)))
    n = publish_to_lake()
    summary = {"start": str(args.start), "end": str(args.end), "rows": n}
    Path("data/last_load.json").write_text(json.dumps(summary))


if __name__ == "__main__":
    main()
