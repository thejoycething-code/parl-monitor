#!/bin/bash
# Mexico's Supreme Court press releases back to 2013 (20 December 2026, thread
# "Close and merge more data gaps"): mx_rulings held only releases first seen
# since October 2026. tools/mx_scjn_backfill.py walks the comunicados list
# with the year filter at "All" (about 426 pages, 2 s apart, ~15 minutes).
# Re-running is safe (held releases are left as they are).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     mx-scjn-backfill >> ~/runner/logs/mx-scjn-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool mxscjn
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Mexico SCJN backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/mx_scjn_backfill.py
case $? in
  0) ;;
  3) echo "  [gap] mx-scjn backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
