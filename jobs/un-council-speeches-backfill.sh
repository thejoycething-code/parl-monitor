#!/bin/bash
# What each state said on our ground in the UN Security Council, 2010 on
# (18 December 2026, thread "Close EU and UN data gaps"): one verbatim record a
# meeting (S/PV.<n>, about 3,800 since 2010), split by speaker
# (tools/un_ga_speeches.py --body council). Re-running is safe (upserts).
#
#   cd ~ && JOB_TIMEOUT=21600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     un-council-speeches-backfill >> ~/runner/logs/un-council-speeches-backfill.log 2>&1 &
#
#     UN_SC_BLOCKS     blocks of a hundred meetings (default 62-101: S/PV.6200 on; 2009 skipped)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool undl
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UN Security Council speeches backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/un_ga_speeches.py --body council --sessions "${UN_SC_BLOCKS:-62-101}"
case $? in
  0) ;;
  3) echo "  [gap] un-ga-speeches recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
