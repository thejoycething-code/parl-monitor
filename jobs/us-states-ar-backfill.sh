#!/bin/bash
# Arkansas roll-call backfill on the Mac Mini, BY HAND (19 November 2026):
# every roll call of the AR bills on our ground already stored for the
# 2025 regular, 2026 fiscal and 2026 special sessions (Open States gives
# Arkansas no votes; the weekly's ar-arkleg read takes roll calls only for
# bills that moved in the last 30 days). tools/us_states_routes.py
# --only ar --ar-backfill; robots.txt and the route's 2 s pace as ever.
#
#   cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh us-states-ar-backfill \
#     >> ~/runner/logs/us-states-ar-backfill.log 2>&1 &
#
#     AR_SESSIONS="2025,2026F,2026S1"   which sessions (Open States' names)
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US Arkansas votes backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/us_states_routes.py --only ar --ar-backfill "${AR_SESSIONS:-2025,2026F,2026S1}" \
  --budget-seconds "${AR_BUDGET:-5400}" || rc=$?
# Exit 1: gaps recorded (said in the log); what was read is still published.
[ "$rc" -eq 1 ] && rc=0
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
