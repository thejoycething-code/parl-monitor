#!/bin/bash
# US Supreme Court opinions of October Terms 2010 to 2023 (16 December 2026,
# thread "Close and merge more data gaps"): us_court_cases began with OT2024,
# so Dobbs, June Medical, NIFLA, Carson, Kennedy and FDA v. Alliance were not
# held. One slip-opinion page a term, one request a second (robots
# Crawl-delay 1). supremecourt.gov keeps no page for OT2020 (it answers with
# the current term's, which tools/us_courts.py now refuses), nor before OT2017
# (redirects to the bound U.S. Reports): those terms are read from the web
# archive's copy of the term's page. Opinions only; the older order lists are
# not read.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     us-courts-backfill >> ~/runner/logs/us-courts-backfill.log 2>&1 &
#
#     US_COURTS_TERMS  two-digit terms (default 10 to 23)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool uscourts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US courts backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/us_courts.py --terms "${US_COURTS_TERMS:-10,11,12,13,14,15,16,17,18,19,20,21,22,23}" --no-orders
case $? in
  0) ;;
  3) echo "  [gap] us-courts backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
