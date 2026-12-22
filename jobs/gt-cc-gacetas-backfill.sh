#!/bin/bash
# Guatemala's Corte de Constitucionalidad decisions from its quarterly Gaceta
# Jurisprudencial (22 December 2026, thread "Close and merge more data gaps"):
# tools/gt_cc_gacetas.py reads every issue's summary of decisions (about 42
# PDFs, 2016 on) into gt_rulings. Re-running is safe; run again each quarter
# (--latest 1 via GT_CC_ARGS) when a new issue is out.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     gt-cc-gacetas-backfill >> ~/runner/logs/gt-cc-gacetas-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool gtcc
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Guatemala court gazette backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/gt_cc_gacetas.py ${GT_CC_ARGS:-}
case $? in
  0) ;;
  3) echo "  [gap] gt-cc-gacetas backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
