#!/bin/bash
# What each state said on our ground in the UN General Assembly's plenary,
# 2010 on (18 December 2026, thread "Close EU and UN data gaps"): one
# verbatim record a meeting from docs.un.org, about 110 a session, split by
# speaker (tools/un_ga_speeches.py). Re-running is safe (upserts).
#
#   cd ~ && JOB_TIMEOUT=21600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     un-ga-speeches-backfill >> ~/runner/logs/un-ga-speeches-backfill.log 2>&1 &
#
#     UN_GA_SESSIONS   sessions to read (default 65-80: September 2010 on)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool undl
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UN GA speeches backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/un_ga_speeches.py --sessions "${UN_GA_SESSIONS:-65-80}"
case $? in
  0) ;;
  3) echo "  [gap] un-ga-speeches recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
