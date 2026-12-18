"""Load AMFI NAV history into the bronze layer of the DuckLake with dlt."""
import argparse
import os
from datetime import date, datetime, timedelta

import dlt
from dlt.destinations.impl.ducklake.configuration import DuckLakeCredentials
from dlt.sources.helpers import requests
from dotenv import load_dotenv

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
    write_disposition={"disposition": "merge", "strategy": "delete-insert"},
)
def nav_history(start, end):
    """Download each window from AMFI and yield parsed NAV rows."""
    for lo, hi in date_windows(start, end):
        params = {"frmdt": lo.strftime("%d-%b-%Y"), "todt": hi.strftime("%d-%b-%Y")}
        resp = requests.get(HISTORY_URL, params=params, timeout=180)
        resp.raise_for_status()
        resp.encoding = "utf-8"
        print(f"fetched {lo} to {hi}: {len(resp.text) / 1e6:.1f} MB")
        yield from parse_history(resp.text)


def _day(text):
    return datetime.strptime(text, "%Y-%m-%d").date()


def main():
    parser = argparse.ArgumentParser(description="Load AMFI NAV history into bronze.")
    parser.add_argument("--start", type=_day, required=True, help="first day, YYYY-MM-DD")
    parser.add_argument("--end", type=_day, default=date.today(), help="last day, YYYY-MM-DD")
    args = parser.parse_args()

    load_dotenv()
    creds = DuckLakeCredentials(
        "fundlens", catalog=os.environ["NEON_DATABASE_URL"], storage="data/lake"
    )
    pipeline = dlt.pipeline(
        pipeline_name="amfi_nav",
        destination=dlt.destinations.ducklake(credentials=creds),
        dataset_name="bronze",
    )
    print(pipeline.run(nav_history(args.start, args.end)))


if __name__ == "__main__":
    main()
