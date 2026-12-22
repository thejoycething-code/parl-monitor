#!/bin/bash
# Chile's Tribunal Constitucional judgments from its public judgment search
# (22 December 2026, thread "Close and merge more data gaps"): the first fill
# of cl_rulings, ahead of the next Chile weekly. tools/cl_tc_rulings.py reads
# the whole index (about 16 requests). Re-running is safe.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     cl-tc-rulings-backfill >> ~/runner/logs/cl-tc-rulings-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool cltc
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Chile TC rulings backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/cl_tc_rulings.py
case $? in
  0) ;;
  3) echo "  [gap] cl-tc-rulings backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
