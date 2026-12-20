#!/bin/bash
# Brazil's Supremo Tribunal Federal acórdãos 2010 on (20 December 2026, thread
# "Close and merge more data gaps"): br_rulings held only June 2026 on, and the
# Informativo's index fails since 12 December. tools/br_stf_backfill.py reads
# the Court's open jurisprudence search a month at a time (about 800 requests,
# 2 s apart, ~45 minutes) and stores the judgments on our ground. Re-running
# is safe (held judgments are left as they are).
#
#     BR_STF_SINCE   first month (default 2010-01)
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     br-stf-backfill >> ~/runner/logs/br-stf-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool brstf
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Brazil STF backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/br_stf_backfill.py --since "${BR_STF_SINCE:-2010-01}"
case $? in
  0) ;;
  3) echo "  [gap] br-stf backfill recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
