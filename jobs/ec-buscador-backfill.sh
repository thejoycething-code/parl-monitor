#!/bin/bash
# Ecuador's Constitutional Court register from its search service (22 December
# 2026, thread "Close and merge more data gaps"): ec_rulings held only the
# WordPress summaries, which start in June 2019. tools/ec_buscador_backfill.py
# lists the whole register (~9,500 rulings, 2008 on; two full-text words,
# 20 a page, 2 s apart, ~35 minutes) and stores what is not yet held.
# Re-running is safe (held rulings are left as they are).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ec-buscador-backfill >> ~/runner/logs/ec-buscador-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool ecbuscador
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Ecuador court search backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/ec_buscador_backfill.py
case $? in
  0) ;;
  3) echo "  [gap] ec-buscador backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
