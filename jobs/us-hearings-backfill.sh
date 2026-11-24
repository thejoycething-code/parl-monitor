#!/bin/bash
# US House committee meetings and their witnesses, back in time, on the Mac
# Mini BY HAND (24 November 2026, Chris: "committee hearings and witnesses").
# tools/us_schedule.py --hearings-since reads the House committee repository
# (docs.house.gov) day by day from yesterday back to HB_SINCE, newest first,
# each meeting's page with its witnesses, and resumes where the last run
# stopped (a day whose meetings were read since 24 November is skipped).
# robots.txt and the client's pace as ever; one budget per run.
#
#   cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh us-hearings-backfill \
#     >> ~/runner/logs/us-hearings-backfill.log 2>&1 &
#
#     HEARINGS_SINCE=2023-01-03   how far back (the 118th Congress's first day)
#     HEARINGS_BUDGET=5400        seconds of reading per run
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US hearings backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/us_schedule.py --hearings-since "${HEARINGS_SINCE:-2023-01-03}" \
  --budget-seconds "${HEARINGS_BUDGET:-5400}" || rc=$?
# Exit 1: gaps recorded (said in the log); what was read is still published.
[ "$rc" -eq 1 ] && rc=0
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
