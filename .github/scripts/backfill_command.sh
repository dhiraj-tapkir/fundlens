#!/usr/bin/env bash
# ChatOps: "/backfill YYYY-MM-DD YYYY-MM-DD" on an issue reloads that date range.
# Needs: BODY, ASSOCIATION, GH_REPO, ISSUE. DRY_RUN=1 skips every write.
set -euo pipefail
: "${BODY:?}" "${ASSOCIATION:?}" "${GH_REPO:?}" "${ISSUE:?}"
MAX_DAYS=31

reply() {
  if [ "${DRY_RUN:-0}" = 1 ]; then echo "[dry run] reply: $1"
  else gh api "repos/$GH_REPO/issues/$ISSUE/comments" -f body="$1" > /dev/null; fi
}

case "$ASSOCIATION" in
  OWNER|MEMBER|COLLABORATOR) ;;
  *) reply "⛔ Only maintainers can run /backfill."; exit 0 ;;
esac

line=$(printf '%s\n' "$BODY" | head -n 1 | tr -d '\r')
re='^/backfill[[:space:]]+([0-9]{4}-[0-9]{2}-[0-9]{2})[[:space:]]+([0-9]{4}-[0-9]{2}-[0-9]{2})[[:space:]]*$'
if [[ ! "$line" =~ $re ]]; then
  reply "Usage: \`/backfill YYYY-MM-DD YYYY-MM-DD\` (start and end, at most $MAX_DAYS days)."; exit 0
fi
start=${BASH_REMATCH[1]}; end=${BASH_REMATCH[2]}

for d in "$start" "$end"; do
  if [ "$(date -u -d "$d" +%F 2>/dev/null)" != "$d" ]; then reply "❌ \`$d\` is not a real date."; exit 0; fi
done
s=$(date -u -d "$start" +%s); e=$(date -u -d "$end" +%s); today=$(date -u +%s)
days=$(( (e - s) / 86400 + 1 ))
if (( e < s )); then reply "❌ The start date is after the end date."; exit 0; fi
if (( e > today )); then reply "❌ \`$end\` is in the future."; exit 0; fi
if (( days > MAX_DAYS )); then reply "❌ $days days requested; the limit is $MAX_DAYS to protect the monthly data-transfer budget."; exit 0; fi

if [ "${DRY_RUN:-0}" = 1 ]; then echo "[dry run] would start daily-refresh: start=$start end=$end ($days days)"; exit 0; fi
if ! gh workflow run daily-refresh.yml -R "$GH_REPO" -f start="$start" -f end="$end"; then
  reply "❌ Could not start daily-refresh (is the workflow enabled?)."; exit 1
fi
reply "🚀 Backfill started for $start to $end ($days days). Follow it in [Actions](https://github.com/$GH_REPO/actions/workflows/daily-refresh.yml)."
