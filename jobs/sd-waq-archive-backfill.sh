#!/bin/bash
# Senedd written questions of mid-2014 to November 2017 (18 December 2026,
# thread "Fill all remaining UK gaps"), BY HAND on the Mac Mini. The store
# held none between June 2014 and WAQ75000 (2 Nov 2017); the Senedd keeps
# those days at senedd.wales/archive/written-questions/, read day by day by
# tools/sd_waq_wayback.py --senedd-archive. Re-running updates rows in place.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh sd-waq-archive-backfill \
#     >> ~/runner/logs/sd-waq-archive-backfill.log 2>&1 &
#
#     SD_WAQ_FROM / SD_WAQ_TO   ISO dates (default 2011-05-01 to 2017-11-30)
#     SD_WAQ_SECONDS            time budget (default 14400)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish. Every
# fetch is archive=False, so the raw archive is neither pulled nor pushed.
# mini_run: collect-outside-lock
# mini_run: lane-pool sdwaq
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Senedd written questions archive backfill}"
export PYTHONUNBUFFERED=1
rc=0
python3 tools/sd_waq_wayback.py --senedd-archive "${SD_WAQ_FROM:-2011-05-01}" "${SD_WAQ_TO:-2017-11-30}" \
  --budget-seconds "${SD_WAQ_SECONDS:-14400}"
case $? in
  0) ;;
  3) echo "  [gap] sd-waq-archive recorded gaps; publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/db_state.py --push || rc=1
exit $rc
