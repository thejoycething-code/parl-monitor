#!/bin/bash
# Constitutional and supreme court rulings back to 2010 for the country
# editions (15 December 2026, thread "Close and merge more data gaps"): every
# <cc>_rulings table was seeded 120 days back when its reader was switched on,
# so most start in mid-2026. Some readers can read their court's whole list
# from an early --since: Belgium's Constitutional Court (2,623 judgments since
# 2012 in a dry run, 218 on our ground) and Slovakia's (108, 2). Re-running is
# safe: the store upserts by ruling key.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     country-courts-backfill >> ~/runner/logs/country-courts-backfill.log 2>&1 &
#
#     COURTS_CC      the countries (default "be sk")
#     COURTS_SINCE   first date (default 2010-01-01)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Country courts backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
for cc in ${COURTS_CC:-be sk}; do
  python3 tools/country_courts.py "$cc" --since "${COURTS_SINCE:-2010-01-01}"
  case $? in
    0) ;;
    3) echo "  [gap] $cc-courts recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
    *) echo "  [gap] $cc-courts failed"; rc=1 ;;
  esac
done
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
