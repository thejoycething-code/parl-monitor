#!/bin/bash
# Swiss Federal Supreme Court leading decisions (BGE) 2010 to May 2025, from
# entscheidsuche.ch (15 December 2026, thread "Close and merge more data gaps":
# ch_rulings began with the Court's daily lists on 26 May 2025). About 3,500
# small JSON records, one a second. Re-running is safe: held decisions are
# skipped, so a run that times out is continued by the next.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ch-bge-backfill >> ~/runner/logs/ch-bge-backfill.log 2>&1 &
#
#     CH_BGE_SINCE    first date (default 2010-01-01)
#     CH_BGE_SECONDS  the reader's clock (default 9000)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Swiss BGE backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/ch_bge_backfill.py --since "${CH_BGE_SINCE:-2010-01-01}" \
  --budget-seconds "${CH_BGE_SECONDS:-9000}"
case $? in
  0) ;;
  3) echo "  [gap] ch-bge recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
