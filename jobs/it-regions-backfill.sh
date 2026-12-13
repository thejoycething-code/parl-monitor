#!/bin/bash
# Italy's regional councils (tools/it_regions.py), BY HAND on the Mac Mini (13
# December 2026): the first read of a new council, or of those the Italy weekly
# ran out of time for (jobs/it-weekly.sh reads them every Saturday).
#
#   cd ~ && IT_REGIONS="abr emr fvg bas vda" JOB_TIMEOUT=5400 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh it-regions-backfill \
#     >> ~/runner/logs/it-regions-backfill.log 2>&1 &
#
#     IT_REGIONS   the councils to read (default: every one)
#
# Sicilia's first read is some 1,290 pages at four or five seconds each: ask
# for it alone, with JOB_TIMEOUT=10800. Cut short, the next run goes on from
# the newest bill it holds.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Italy regions backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/it_regions.py ${IT_REGIONS:+--region $IT_REGIONS} \
  --budget-seconds "$(bash tools/collector_budget.sh 10000 "$SECONDS")"
case $? in
  0) ;;
  3) echo "  [gap] some councils were not read (lines above); the rest stand. Not a failure." ;;
  *) rc=1 ;;
esac
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
