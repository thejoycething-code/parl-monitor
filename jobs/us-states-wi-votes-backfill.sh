#!/bin/bash
# Wisconsin's totals-only roll calls named from the Legislature's journals, on
# the Mac Mini, BY HAND (24 December 2026): tools/us_states_wi_votes.py, whose
# pages come through the GitHub relay (src/us_relay.py; docs.legis.wisconsin.gov
# answers only GitHub's US runners), a few short relay runs. The state texts
# backfill (jobs/us-states-texts-backfill.sh) runs the same reader; this is it
# alone, for a rerun that need not wait for the texts. The reader stops asking
# after WI_BUDGET_S (40 minutes) and stores what it read; runs it read are kept
# six hours, so a rerun goes on from there.
#
#   cd ~ && JOB_TIMEOUT=3600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     us-states-wi-votes-backfill >> ~/runner/logs/us-states-wi-votes-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US states WI votes}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/us_states_wi_votes.py || r=$?
# Exit 3: roll calls not named are gaps, said in the log; not a failure.
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=1; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
