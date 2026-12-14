#!/bin/bash
# Scottish and Northern Irish court rulings back to 2010 (14 December 2026,
# thread "Fill all remaining UK gaps": Chris, "what about rulings ... across
# UK"), BY HAND on the Mac Mini. The Sunday pull's reader (tools/uk_courts.py)
# with an early start: about 13,000 Scottish opinions and 300 or so NI
# decisions a year, each PDF read once. Re-running is safe: held rulings are
# skipped, so a run that times out is continued by the next.
#
#   cd ~ && JOB_TIMEOUT=21600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     uk-courts-backfill >> ~/runner/logs/uk-courts-backfill.log 2>&1 &
#
#     UK_COURTS_SINCE    first date (default 2010-01-01)
#     UK_COURTS_ONLY     sc or ni (default both)
#     UK_COURTS_SECONDS  the reader's clock (default 18000)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# Its own lane (lane-courts-1): never waits behind a four-hour backfill.
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK courts backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/uk_courts.py --since "${UK_COURTS_SINCE:-2010-01-01}" \
  ${UK_COURTS_ONLY:+--only "$UK_COURTS_ONLY"} --budget-seconds "${UK_COURTS_SECONDS:-18000}"
case $? in
  0) ;;
  3) echo "  [gap] uk-courts recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
