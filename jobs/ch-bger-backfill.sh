#!/bin/bash
# Swiss Federal Supreme Court ordinary judgments 26 May 2025 to 15 June 2026,
# from entscheidsuche.ch (16 December 2026, thread "Close and merge more data
# gaps"): the daily lists on search.bger.ch were read only for the weekly
# window, and that site answers the Mini with a bot check (never got round).
# About 8,900 judgments in the window, most not held: one HTML page a second.
# Re-running is safe: held dockets are skipped, so a run that times out is
# continued by the next.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ch-bger-backfill >> ~/runner/logs/ch-bger-backfill.log 2>&1 &
#
#     CH_BGER_SINCE   first date (default 2025-05-26)
#     CH_BGER_UNTIL   last date (default 2026-06-15)
#     CH_BGER_SECONDS  the reader's clock (default 12000; start with JOB_TIMEOUT=14000)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Swiss BGer backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/ch_bger_backfill.py --since "${CH_BGER_SINCE:-2025-05-26}" --until "${CH_BGER_UNTIL:-2026-06-15}" \
  --budget-seconds "${CH_BGER_SECONDS:-12000}"
case $? in
  0) ;;
  3) echo "  [gap] ch-bger recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
