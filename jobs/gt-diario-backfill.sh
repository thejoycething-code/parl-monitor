#!/bin/bash
# Guatemala: the Congreso's plenary speeches from the Diario de Sesiones PDFs
# it sent in answer to information request 727-2026 (Resolución 756-2026, 18
# November 2026), BY HAND on the Mac Mini (19 November 2026: Chris, "Yes
# please"). Not a feed and not scheduled (no plist, no workflow).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh gt-diario-backfill \
#     >> ~/runner/logs/gt-diario-backfill.log 2>&1 &
#
#     GT_DIARIO_DIR   the folder of PDFs (default ~/runner/gt-diarios, on the SSD)
#
# Reads every PDF in the folder (tools/gt_chamber.py --dir); a session read
# cleanly is skipped next time, so a later batch is added by copying its PDFs
# in and running this again. No network: nothing goes to data/raw, so only the
# store is published.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Guatemala Diario backfill}"
export PYTHONUNBUFFERED=1
GT_DIARIO_DIR="${GT_DIARIO_DIR:-$HOME/runner/gt-diarios}"
[ -d "$GT_DIARIO_DIR" ] || { echo "no folder of Diario PDFs at $GT_DIARIO_DIR"; exit 2; }
echo "gt-diario: $(ls "$GT_DIARIO_DIR"/*.pdf 2>/dev/null | wc -l | tr -d ' ') PDF(s) in $GT_DIARIO_DIR"
rc=0
python3 tools/gt_chamber.py --dir "$GT_DIARIO_DIR"
case $? in
  0) ;;
  3) echo "  [gap] gaps were recorded (gaps table, lines above); a session read badly stays owed for the next run. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/db_state.py --push || rc=1
exit $rc
