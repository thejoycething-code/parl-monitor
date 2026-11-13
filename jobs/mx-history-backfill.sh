#!/bin/bash
# Mexico history, the Mac Mini's half: the CLOCK, not the work.
#
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
#
# Run by hand: tools/mini_run.sh mx-history-backfill (13 November 2026: Chris, "Let's
# do an extra two history runs"). The Chamber of Deputies' hosts refuse UK
# addresses, so this dispatches .github/workflows/mx-history.yml, which runs
# jobs/mx-history-collect.sh against the store on GitHub's runner, and holds
# the Mini's lock until that run has published, so no Mini job publishes the
# store under it (the 10 October lesson in jobs/mx-weekly.sh). Each run costs
# up to about an hour of Actions minutes: run it only when Chris asks.
#
# Start it with the lock held for the whole GitHub run (about 60 minutes):
#     MINI_YIELD=0 JOB_TIMEOUT=6000 tools/mini_run.sh mx-history-backfill
#
#     MX_HISTORY_SECONDS  the GitHub run's clock (default 2700)
#     MX_HISTORY_LEGS     legislatures, in order (default "65 64")
set -eo pipefail
cd "$(dirname "$0")/.."
REPO="thejoycething-code/parl-monitor"
REF="${RUNNER_REF:-main}"
since=$(date -u +%Y-%m-%dT%H:%M:%SZ)
gh workflow run mx-history.yml -R "$REPO" --ref "$REF" \
  -f seconds="${MX_HISTORY_SECONDS:-2700}" -f legislatures="${MX_HISTORY_LEGS:-65 64}"
echo "mx-history: dispatched mx-history.yml on $REF"
run_id=
for _ in $(seq 1 20); do
  sleep 6
  run_id=$(gh run list -R "$REPO" --workflow mx-history.yml --event workflow_dispatch \
           --branch "$REF" -L 5 --json databaseId,createdAt \
           --jq "[.[] | select(.createdAt >= \"$since\")][0].databaseId // empty")
  [ -n "$run_id" ] && break
done
if [ -z "$run_id" ]; then
  echo "mx-history: the dispatched run never appeared; nothing was collected" >&2
  exit 1
fi
echo "mx-history: waiting for GitHub run $run_id, holding the Mini's lock"
if ! gh run watch "$run_id" -R "$REPO" --exit-status >/dev/null; then
  echo "mx-history: GitHub run $run_id failed: https://github.com/$REPO/actions/runs/$run_id" >&2
  exit 1
fi
echo "mx-history: GitHub run $run_id collected and published"
