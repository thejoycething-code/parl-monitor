#!/bin/bash
# Peru's Constitutional Tribunal judgments from its own search (22 December
# 2026, thread "Close and merge more data gaps"): pe_rulings held only the
# Tribunal's press notes. tools/pe_tc_rulings.py asks the search for every
# tier-1 term the Spanish taxonomy keeps for Peru (up to 30 pages of 10 a
# term, 2 s apart; a few hours) and stores each judgment found.
# Re-running is safe.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     pe-tc-rulings-backfill >> ~/runner/logs/pe-tc-rulings-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool petc
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Peru TC rulings backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/pe_tc_rulings.py
case $? in
  0) ;;
  3) echo "  [gap] pe-tc-rulings backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
