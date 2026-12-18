#!/bin/bash
# The 8 wrong Sí rows of the Dominican Senate's acta 0123, vote 001 (8 July
# 2026) deleted ONCE, on the Mac Mini, BY HAND (18 December 2026; Chris chose
# "Delete them" on the decision card): tools/do_senate_drop_rows.py. It saves
# the rows to data/do/removed/ first and deletes nothing unless the store is
# exactly as expected; run again, it does nothing.
#
#   cd ~ && JOB_TIMEOUT=3600 nohup ~/runner/parl-monitor/tools/mini_run.sh do-senate-drop-rows \
#     >> ~/runner/logs/do-senate-drop-rows.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Dominican Senate row removal}"
export PYTHONUNBUFFERED=1
rc=0
python3 tools/do_senate_drop_rows.py || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
