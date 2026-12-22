#!/bin/bash
# UK Supreme Court cases back to 2009 (15 December 2026, thread "Fill all
# remaining UK gaps"), BY HAND on the Mac Mini. The store held about 20 cases
# from before 2025; tools/pull_judgments.py --years walks each year's case
# pages on www.supremecourt.uk by number, one request a second. Re-running is
# safe: decided cases already stored are skipped.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh uksc-backfill \
#     >> ~/runner/logs/uksc-backfill.log 2>&1 &
#
#     UKSC_YEARS   years to walk (default 2009-2024)
#     UKSC_COURT   uksc (default) or jcpc, the Privy Council (22 December 2026)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool uksc
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK Supreme Court backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/pull_judgments.py --court "${UKSC_COURT:-uksc}" --years "${UKSC_YEARS:-2009-2024}" || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
