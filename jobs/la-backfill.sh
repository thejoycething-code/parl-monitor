#!/bin/bash
# London Assembly back to autumn 2010 (13 December 2026, thread "Fill all
# remaining UK gaps": Chris, "work on all of them"), BY HAND on the Mac Mini.
# The same reader the Sunday pull runs (tools/la_pull.py), a year at a time,
# in a lane of its own so it never waits behind a six-hour history drain.
#
#   cd ~ && LA_YEARS="2010 2011 2012" JOB_TIMEOUT=14400 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh la-backfill \
#     >> ~/runner/logs/la-backfill.log 2>&1 &
#
#     LA_YEARS   years to read (default 2010 to last year); re-reading a year
#                is safe (rows are keyed on meeting and question number)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# Its own lane (lane-london-1): never waits behind a four-hour backfill.
# mini_run: lane-pool london
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-London Assembly backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
years="${LA_YEARS:-$(seq 2010 $(( $(date +%Y) - 1 )) | tr '\n' ' ')}"
rc=0
for y in $years; do
  python3 tools/la_pull.py --year "$y" ${LA_TRANSCRIPTS_ONLY:+--transcripts-only}
  case $? in
    0) ;;
    3) echo "  [gap] la $y recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
    *) rc=1 ;;
  esac
done
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
