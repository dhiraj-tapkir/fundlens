#!/usr/bin/env bash
# Opens one issue when the daily refresh fails, comments on it if it keeps failing,
# and closes it once a run succeeds again.
# Needs: GH_REPO, RESULT (success / failure / cancelled), RUN_URL. GH_TOKEN in CI.
set -euo pipefail

: "${GH_REPO:?GH_REPO is required}"
: "${RESULT:?RESULT is required}"
: "${RUN_URL:?RUN_URL is required}"

label="pipeline-failure"
stamp=$(date -u +"%Y-%m-%d %H:%M UTC")

# make sure the label exists (GitHub returns an error if it already does, which is fine)
gh api "repos/$GH_REPO/labels" -f name="$label" -f color=B60205 \
  -f description="Opened by fundlens-bot when the daily refresh fails" > /dev/null 2>&1 || true

open_issue=$(gh api "repos/$GH_REPO/issues?labels=$label&state=open" --jq '.[0].number // empty')

# the list endpoint can lag a few seconds behind, so confirm the state on the issue itself
if [ -n "$open_issue" ] && [ "$(gh api "repos/$GH_REPO/issues/$open_issue" --jq .state)" != "open" ]; then
  open_issue=""
fi

if [ "$RESULT" = "success" ]; then
  if [ -n "$open_issue" ]; then
    gh api "repos/$GH_REPO/issues/$open_issue/comments" \
      -f body="✅ Recovered on $stamp: the daily refresh succeeded again. [View the run]($RUN_URL)" > /dev/null
    gh api -X PATCH "repos/$GH_REPO/issues/$open_issue" -f state=closed -f state_reason=completed > /dev/null
    echo "closed issue #$open_issue"
  else
    echo "all good, nothing to close"
  fi
else
  if [ -n "$open_issue" ]; then
    gh api "repos/$GH_REPO/issues/$open_issue/comments" \
      -f body="❌ Failed again on $stamp (result: $RESULT). [View the run]($RUN_URL)" > /dev/null
    echo "commented on issue #$open_issue"
  else
    body="The daily refresh failed on $stamp (result: $RESULT).

[View the failed run]($RUN_URL)

**Where to look**
- Only the failing step's log: \`gh run view --log-failed\`
- Freshness and recent runs: the FundLens Pipeline Ops dashboard in Grafana

fundlens-bot will close this issue automatically once a run succeeds."
    number=$(gh api "repos/$GH_REPO/issues" -f title="Daily refresh is failing" \
      -f body="$body" -f "labels[]=$label" --jq .number)
    echo "opened issue #$number"
  fi
fi
