#!/bin/bash
# Teacher misconduct panel outcomes (the Teaching Regulation Agency) back to
# 2012 (22 December 2026: teachers disciplined over their beliefs reach a
# professional conduct panel, not an employment tribunal), BY HAND on the Mac
# Mini. The Sunday pull's reader (tools/uk_tra.py) with an early start: about
# 1,700 outcomes on GOV.UK, each panel's PDF read once. Re-running is safe:
# held outcomes are skipped.
#
#   cd ~ && JOB_TIMEOUT=10800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     uk-tra-backfill >> ~/runner/logs/uk-tra-backfill.log 2>&1 &
#
#     UK_TRA_SINCE    first publication date (default 2012-01-01)
#     UK_TRA_SECONDS  the reader's clock (default 9000)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courtsgovuk
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK teacher misconduct backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/uk_tra.py --since "${UK_TRA_SINCE:-2012-01-01}" --budget-seconds "${UK_TRA_SECONDS:-9000}"
case $? in
  0) ;;
  3) echo "  [gap] uk-tra recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
# Narrow the held rows by their stored terms (the gate's dropped terms, 22 Dec 2026).
python3 tools/uk_tra.py --regate || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
