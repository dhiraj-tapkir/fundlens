"""Weekly digest for FundLens: what the pipeline and the repo did in the last 7 days.

Posts one GitHub issue per week (label weekly-digest) and closes last week's.
Run with --dry-run to print the markdown instead of posting.
"""
import argparse
import os
from datetime import datetime, timedelta, timezone

import requests

API = "https://api.github.com"
REPO = os.environ.get("GH_REPO", "dhiraj-tapkir/fundlens")
LABEL = "weekly-digest"


def gh(method, path, **kwargs):
    headers = {"Authorization": f"Bearer {os.environ['GH_TOKEN']}", "Accept": "application/vnd.github+json"}
    r = requests.request(method, f"{API}{path}", headers=headers, timeout=30, **kwargs)
    r.raise_for_status()
    return r.json() if r.content else None


def repo_section(since):
    day = since.date().isoformat()
    merged = gh("GET", "/search/issues", params={"q": f"repo:{REPO} is:pr is:merged merged:>={day}", "per_page": 100})["items"]
    bots = [p for p in merged if p["user"]["type"] == "Bot"]
    runs = gh("GET", f"/repos/{REPO}/actions/runs", params={"created": f">={day}", "per_page": 100})["workflow_runs"]
    failed = [r for r in runs if r["conclusion"] == "failure"]
    incidents = gh("GET", f"/repos/{REPO}/issues", params={"labels": "pipeline-failure", "state": "open"})
    lines = ["### Repository", f"- PRs merged: **{len(merged)}** ({len(bots)} by bots)"]
    lines += [f"  - #{p['number']} {p['title']}" for p in merged[:15]]
    lines += [f"- Workflow runs: **{len(runs)}**, failed: **{len(failed)}**",
              f"- Open pipeline incidents: **{len(incidents)}**"]
    return lines


def pipeline_section(since):
    try:
        import duckdb
        from dotenv import load_dotenv

        load_dotenv(".env")
        con = duckdb.connect()
        con.sql(f"attach '{os.environ['NEON_DATABASE_URL']}' as neon (type postgres, read_only)")
        runs, ok, rows, last_ok, latest = con.execute("""
            select count(*),
                   count(*) filter (where status = 'success'),
                   coalesce(sum(rows_appended), 0),
                   max(run_at) filter (where status = 'success'),
                   max(load_end)
            from neon.serving.pipeline_runs
            where run_at >= ?
        """, [since]).fetchall()[0]
    except Exception as e:
        # only the error type, never the message: messages can carry connection details
        return ["### Pipeline", f"- Stats unavailable this week ({type(e).__name__}, database unreachable)"]
    return ["### Pipeline",
            f"- Runs: **{runs}**, successful: **{ok}**",
            f"- Rows appended to bronze: **{rows:,}**",
            f"- Last successful run: **{last_ok:%Y-%m-%d %H:%M} UTC**" if last_ok else "- Last successful run: **none this week**",
            f"- Latest NAV date loaded: **{latest}**" if latest else "- Latest NAV date loaded: **n/a**"]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="print the digest instead of posting it")
    args = parser.parse_args()

    now = datetime.now(timezone.utc)
    since = now - timedelta(days=7)
    title = f"Weekly digest: {since:%d %b} to {now:%d %b %Y}"
    body = "\n".join([f"## {title}", "", *pipeline_section(since), "", *repo_section(since), "",
                      "<sub>Posted by fundlens-bot every Monday. Last week's digest is closed automatically.</sub>"])
    if args.dry_run:
        print(body)
        return

    try:
        gh("POST", f"/repos/{REPO}/labels", json={"name": LABEL, "color": "0E8A16", "description": "Weekly summary by fundlens-bot"})
    except requests.HTTPError:
        pass  # label already exists
    for old in gh("GET", f"/repos/{REPO}/issues", params={"labels": LABEL, "state": "open"}):
        gh("PATCH", f"/repos/{REPO}/issues/{old['number']}", json={"state": "closed", "state_reason": "completed"})
        print(f"closed last digest #{old['number']}")
    issue = gh("POST", f"/repos/{REPO}/issues", json={"title": title, "body": body, "labels": [LABEL]})
    print(f"posted digest #{issue['number']}")


if __name__ == "__main__":
    main()
