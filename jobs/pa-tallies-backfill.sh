#!/bin/bash
# Panama's plenary and committee vote tallies back to 2010 from Legispan's
# actas, on the Mac Mini, BY HAND (11 December 2026, gap filling): the weekly
# reads only the month under the newest acta; this reads the older actas,
# resuming each run a page under those already stored. Totals only: the
# Asamblea publishes no member positions (docs/panama-scope.md). A tally
# joins a bill only of its own five-year term (bill numbers restart).
#
#   cd ~ && JOB_TIMEOUT=10800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     pa-tallies-backfill >> ~/runner/logs/pa-tallies-backfill.log 2>&1 &
#
#     BACK_TO   read down to this date (default 2010-01-01)
#     MINUTES   clock for the reading (default 150)
#     RESTART   1: the committees' actas alone, again from the newest (once,
#               after their counts' reader changed, 14 December 2026)
#     PAGES     search pages per kind per run (default 150; 20 actas a page)
#
# Run it until the log has no "older actas remain" or "clock ran out" line.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Panama tallies backfill}"
export PYTHONUNBUFFERED=1
BACK_TO="${BACK_TO:-2010-01-01}"
[[ "$BACK_TO" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "BACK_TO must be YYYY-MM-DD, not '$BACK_TO'"; exit 2; }
MINUTES="${MINUTES:-150}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
PAGES="${PAGES:-150}"
[[ "$PAGES" =~ ^[0-9]+$ ]] || { echo "PAGES must be a number, not '$PAGES'"; exit 2; }
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/pa_tallies.py --back-to "$BACK_TO" --max-pages "$PAGES" \
  ${RESTART:+--restart} --budget-seconds $(( MINUTES * 60 )) || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] pa-tallies history: actas left to read or pages unreadable; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
