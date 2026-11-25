#!/bin/bash
# The state legislatures' positions named without an id, linked to past
# legislators on the Mac Mini, BY HAND (25 November 2026): one request for
# Open States' people repository (tools/us_states_past_people.py), archived
# before it is read; a position gets a person only on one unique match with
# whoever held a seat in that chamber on the vote's date. Rerun it after the
# us:states history (jobs/us-states-history-backfill.sh) reads more sessions.
#
#   cd ~ && JOB_TIMEOUT=3600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     us-states-voter-link-backfill >> ~/runner/logs/us-states-voter-link-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US states voter links}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/us_states_past_people.py || rc=$?
# Exit 1: the tarball was refused (a gap, said in the log); nothing linked.
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
