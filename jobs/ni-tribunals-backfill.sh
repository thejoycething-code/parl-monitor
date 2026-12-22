#!/bin/bash
# Northern Ireland Industrial Tribunals and Fair Employment Tribunal decisions
# back to 2007 (22 December 2026, Chris: "no records ... for employment
# tribunals"), BY HAND on the Mac Mini. The Sunday pull's reader
# (tools/ni_tribunals.py) over every year: about 75 decisions a year in its
# types of claim, each a PDF fetched by the tribunal's own form, two seconds
# apart. Re-running is safe: held decisions are skipped.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ni-tribunals-backfill >> ~/runner/logs/ni-tribunals-backfill.log 2>&1 &
#
#     NI_TRIBUNALS_FROM     first year (default 2007)
#     NI_TRIBUNALS_SECONDS  the reader's clock (default 10800)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-NI tribunals backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
# NI_TRIBUNALS_REGATE_ONLY=1: only narrow the held decisions (22 December 2026:
# a run that spent its clock reading never reached the re-gate).
if [ "${NI_TRIBUNALS_REGATE_ONLY:-0}" != 1 ]; then
python3 tools/ni_tribunals.py --from-year "${NI_TRIBUNALS_FROM:-2007}" \
  --budget-seconds "${NI_TRIBUNALS_SECONDS:-10800}"
case $? in
  0) ;;
  3) echo "  [gap] ni-tribunals recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
fi
# Narrow the held rows by their stored terms (the gate's dropped terms, 22 Dec 2026).
python3 tools/ni_tribunals.py --regate || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
