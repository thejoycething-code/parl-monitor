#!/bin/bash
# Find Case Law history back to 2010 for the courts the weekly sweep reads
# (tools/fcl_backfill.py), BY HAND on the Mac Mini, ONLY ONCE The National
# Archives has granted the computational analysis licence Chris applied for on
# 22 December 2026: then run it with FCL_LICENSED=1. It reads at a gentle pace
# and only between 19:00 and 07:00 London, as the application promised, so a
# run started by day waits for the evening; re-running carries on where the
# last stopped (fcl_read). Ends with the courts' re-gate of what it stored.
#
#   cd ~ && JOB_TIMEOUT=43200 FCL_LICENSED=1 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     fcl-backfill >> ~/runner/logs/fcl-backfill.log 2>&1 &
#
#     FCL_LICENSED    1 once the licence is granted (required)
#     FCL_SINCE       first date (default 2010-01-01)
#     FCL_SECONDS     the reader's clock (default 41400)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool fcl
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Find Case Law backfill}"
export PYTHONUNBUFFERED=1
if [ "${FCL_LICENSED:-0}" != 1 ]; then
  echo "fcl-backfill is held until The National Archives grants the licence (FCL_LICENSED=1)."
  exit 0
fi
# Wait for the evening: the application promised reading outside working hours.
while :; do h=$(TZ=Europe/London date +%H); [ "$h" -ge 19 ] || [ "$h" -lt 7 ] && break; sleep 600; done
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/fcl_backfill.py --since "${FCL_SINCE:-2010-01-01}" --budget-seconds "${FCL_SECONDS:-41400}"
case $? in
  0) ;;
  3) echo "  [gap] fcl-backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/regate_courts.py --terms-only || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
