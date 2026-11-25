#!/bin/bash
# The US state legislatures' past sessions on the Mac Mini, BY HAND (25
# November 2026): the us:states history plan (src/history_plans.py), a year
# of sessions a period, newest first, back to 2010: every past session's Open
# States bulk file, read whole through the weekly's reader
# (tools/us_states_history.py), bills on our ground with their votes and
# every position. Resumes by itself; stops at the first login page.
# Named *-backfill so tools/mini_run.sh gives it a backfill lane and the
# yield rules (a scheduled job never waits behind it).
#
#   cd ~ && JOB_TIMEOUT=15600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     us-states-history-backfill >> ~/runner/logs/us-states-history-backfill.log 2>&1 &
#
#     HB_MINUTES    the clock (default 240)
#     HB_PERIODS    some years only: "2024,2023"
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's or the drain's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US states history}"
export HB_COUNTRY=us HB_KIND=states
unset HB_PLANS
exec bash jobs/history-backfill.sh
