#!/bin/bash
# Argentina's Supreme Court: every sitting day's rulings since February 2015
# from the Acuerdos pages (20 December 2026, thread "Close and merge more data
# gaps"). tools/ar_csjn_acuerdos.py lists each day's rulings, reads the
# summaries of those the carátula and subject put on our ground, and stores
# the ones still on our ground after that. Newest day first, 1 s apart; the
# Court's reCAPTCHA pages are never asked. Re-running is safe.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-csjn-acuerdos-backfill >> ~/runner/logs/ar-csjn-acuerdos-backfill.log 2>&1 &
#
#     AR_ACUERDOS_SINCE   oldest day (default 2015-01-01)
#     AR_ACUERDOS_UNTIL   newest day (default today; a budget gap names where to resume)
#     AR_ACUERDOS_BUDGET  seconds of reading (default 21600)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool arcsjn
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina CSJN acuerdos backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/ar_csjn_acuerdos.py --since "${AR_ACUERDOS_SINCE:-2015-01-01}" \
  ${AR_ACUERDOS_UNTIL:+--until "$AR_ACUERDOS_UNTIL"} --budget-seconds "${AR_ACUERDOS_BUDGET:-21600}"
case $? in
  0) ;;
  3) echo "  [gap] ar-csjn acuerdos recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
