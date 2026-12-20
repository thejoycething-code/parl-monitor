#!/bin/bash
# Argentina's Supreme Court (CSJN) rulings back to 2010, the paged walk of
# jobs/country-courts-backfill.sh for Argentina alone, in an ordinary backfill
# lane (20 December 2026, thread "Close and merge more data gaps"): the courts
# lane was held for eight hours by pt-courts-backfill, and sjconsulta.csjn.gov.ar
# is a different site. Re-running is safe: the store upserts by ruling key.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-courts-backfill >> ~/runner/logs/ar-courts-backfill.log 2>&1 &
#
#     COURTS_SINCE   first date (default 2010-01-01)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a
# backfill lane, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina courts backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
COURTS_PAGE_CAP=2000 python3 tools/country_courts.py ar --since "${COURTS_SINCE:-2010-01-01}" \
  --budget-seconds 3600
case $? in
  0) ;;
  3) echo "  [gap] ar-courts recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) echo "  [gap] ar-courts failed"; rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
