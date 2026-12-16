#!/bin/bash
# Westminster select committee questioning on our ground, every transcript
# the Committees API holds (about 16,500 since 2015; 16 December 2026, thread
# "Fill all remaining UK gaps"), BY HAND on the Mac Mini. Re-running reads
# only transcripts not yet read (uk_oral_evidence_reads).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh uk-oral-evidence-backfill \
#     >> ~/runner/logs/uk-oral-evidence-backfill.log 2>&1 &
#
#     UK_OE_SINCE     first meeting date (default 2010-01-01)
#     UK_OE_SECONDS   time budget (default 18000)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish. Every
# fetch is archive=False, so the raw archive is neither pulled nor pushed.
# mini_run: collect-outside-lock
# mini_run: lane-pool ukoe
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK oral evidence backfill}"
export PYTHONUNBUFFERED=1
rc=0
python3 tools/uk_oral_evidence.py --since "${UK_OE_SINCE:-2010-01-01}" \
  --budget-seconds "${UK_OE_SECONDS:-18000}" --gaps-ok || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
