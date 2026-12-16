#!/bin/bash
# Senedd committee transcripts back to May 2016 (16 December 2026, thread
# "Fill all remaining UK gaps"), BY HAND on the Mac Mini. The store held
# committee contributions for 2026 only: the weekly reads the newest index
# pages and the unfiltered index stops at 100 transcripts.
# tools/sd_committees.py --backfill reads the Record month by month.
# Re-running is safe: contributions are keyed on meeting and block id.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh sd-committees-backfill \
#     >> ~/runner/logs/sd-committees-backfill.log 2>&1 &
#
#     SD_COMMITTEES_FROM / SD_COMMITTEES_TO   months, YYYY-MM (default 2016-05 to last month)
#     SD_COMMITTEES_SECONDS                   time budget (default 18000)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish. Every
# fetch is archive=False, so the raw archive is neither pulled nor pushed.
# mini_run: collect-outside-lock
# mini_run: lane-pool sdcommittees
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Senedd weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Senedd committees backfill}"
export PYTHONUNBUFFERED=1
rc=0
python3 tools/sd_committees.py --backfill "${SD_COMMITTEES_FROM:-2016-05}" \
  "${SD_COMMITTEES_TO:-$(date -v-1m +%Y-%m 2>/dev/null || date -d '1 month ago' +%Y-%m)}" || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
