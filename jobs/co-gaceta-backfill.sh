#!/bin/bash
# Colombia's Senate roll calls since September 2024, the backlog, on the Mac
# Mini BY HAND (13 November 2026): every Gaceta del Congreso issue from
# about September 2024 to today, classified from page 1 (two Range requests
# each, about 5,000 issues, about four hours at a request a second), the
# Senate plenary actas among them read in full. The weekly step
# (jobs/co-weekly.sh) does the same for a week's new issues in five minutes;
# this is that step with a long clock. It resumes where it stopped (the
# co_gacetas ledger), yields to scheduled jobs (src/drain.py), and runs the
# bill look-up after, so the new divisions get their titles and areas.
#
#   cd ~ && JOB_TIMEOUT=18000 nohup ~/runner/parl-monitor/tools/mini_run.sh co-gaceta-backfill \
#     >> ~/runner/logs/co-gaceta-backfill.log 2>&1 &
#
#     CO_GACETA_SECONDS=14400   the clock (default four hours)
#     CO_GACETA_REREAD=true     read every Senate acta already found again
#                               (after a parser fix); no new issues are lost
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Colombia Gaceta backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
extra=""
[ "${CO_GACETA_REREAD:-}" = "true" ] && extra="--reread"
python3 tools/co_gaceta.py --budget-seconds "${CO_GACETA_SECONDS:-14400}" $extra || rc=$?
if [ "$rc" -eq 3 ]; then
  echo "  [gap] co-gaceta recorded gaps; publishing what it stored"
  rc=0
fi
if [ "$rc" -ne 0 ]; then
  echo "co-gaceta failed (exit $rc); nothing published"
  exit "$rc"
fi
# Title and classify the new divisions from the bill registers (offline
# except for the Cámara register request and a few Senate POSTs).
python3 tools/co_rollcalls.py --no-bills --no-attendance --budget-seconds 900 \
  || echo "  [gap] co-rollcalls bill look-up recorded gaps; publishing anyway"
python3 tools/raw_state.py --push
python3 tools/db_state.py --push
