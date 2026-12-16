#!/bin/bash
# Westminster speeches the Hansard term search never asked for (15 December
# 2026, thread "Fill all remaining UK gaps"), BY HAND on the Mac Mini:
# tools/backfill_debates_twfy.py reads every sitting day of mySociety's
# Hansard scrape (Commons, Westminster Hall, Lords) and adds the speeches on
# our ground by members with none held that day. Re-running is safe.
#
#   cd ~ && UK_DEBATES_FROM=2010-01-01 UK_DEBATES_TO=2013-12-31 JOB_TIMEOUT=21600 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh uk-debates-twfy-backfill \
#     >> ~/runner/logs/uk-debates-twfy-backfill.log 2>&1 &
#
#     UK_DEBATES_FROM, UK_DEBATES_TO   the range (default 2010-01-01 to today)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool ukdebates
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK debates TWFY backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/backfill_debates_twfy.py "${UK_DEBATES_FROM:-2010-01-01}" "${UK_DEBATES_TO:-$(date +%F)}" \
    ${UK_DEBATES_FOLDERS:+--folders "$UK_DEBATES_FOLDERS"} || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
