#!/bin/bash
# What each state said on our ground in the UN General Assembly's Third Committee,
# 2010 on (18 December 2026, thread "Close EU and UN data gaps"): one
# summary record a meeting (A/C.3/<session>/SR.<n>), about 50 a session, split by
# speaker (tools/un_ga_speeches.py --body third). Re-running is safe (upserts).
#
#   cd ~ && JOB_TIMEOUT=21600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     un-third-committee-backfill >> ~/runner/logs/un-third-committee-backfill.log 2>&1 &
#
#     UN_C3_SESSIONS   sessions to read (default 65-80: September 2010 on)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool undl
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UN Third Committee backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/un_ga_speeches.py --body third --sessions "${UN_C3_SESSIONS:-65-80}"
case $? in
  0) ;;
  3) echo "  [gap] un-ga-speeches recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
