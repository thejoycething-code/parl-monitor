#!/bin/bash
# Northern Ireland Assembly speeches (January 2010 to 9 September 2012) from
# the Assembly's archived Official Reports (14 December 2026, thread "Fill all
# remaining UK gaps"), BY HAND on the Mac Mini, once.
#
#   cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh ni-archive-backfill \
#     >> ~/runner/logs/ni-archive-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool ni-archive
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-NI speeches archive backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/ni_speeches_archive.py --budget-seconds "${NI_ARCHIVE_SECONDS:-6000}"
case $? in
  0) ;;
  3) echo "  [gap] ni-archive recorded gaps; publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
