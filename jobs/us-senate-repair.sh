#!/bin/bash
# US Senate repair on the Mac Mini, BY HAND (19 November 2026): the positions
# the Congressional Record copies of 2021-2022 left out because GPO's text cut
# a list's last name short ("Wyde" for Wyden), stored before find_cut. Reads
# those days again (tools/us_senate_record.py --repair-cut) and only ADDS the
# missing positions; nothing stored is changed or deleted.
#
#   cd ~ && JOB_TIMEOUT=3600 nohup ~/runner/parl-monitor/tools/mini_run.sh us-senate-repair \
#     >> ~/runner/logs/us-senate-repair.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US Senate repair}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/us_senate_record.py --repair-cut --budget-seconds 2700 || rc=$?
# Exit 3: some votes left as they were (said in the log); still publish.
[ "$rc" -eq 3 ] && rc=0
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
