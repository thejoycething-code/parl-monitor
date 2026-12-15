#!/bin/bash
# Duplicate vote rows moved to their side tables, on the Mac Mini, BY HAND
# (Chris, 11 December 2026; src/votes_set_aside.py). No vote is deleted.
#
#   cd ~ && CC=be,pe nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     votes-set-aside >> ~/runner/logs/votes-set-aside.log 2>&1 &
#
#     CC        be (Bern), pe (Peru), perow (72 rows of Peru's by name), pediv (Peru's vote records), cl (Chile's Senate), ca (PEI), co (Colombia's Senate), comma-separated
#     RESTORE   1: put every row back instead
#
# No network and no raw files, so it runs under the writers' lock, not in a lane.
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Votes set aside}"
export PYTHONUNBUFFERED=1
CC="${CC:-}"
[[ "$CC" =~ ^(be|pe|perow|pediv|cl|ca|co)(,(be|pe|perow|pediv|cl|ca|co))*$ ]] || { echo "CC must be be, pe, perow, pediv, cl, ca or co, not '$CC'"; exit 2; }
args=()
[ "${RESTORE:-0}" = 1 ] && args+=(--restore)
rc=0
python3 tools/votes_set_aside.py --cc "$CC" ${args[@]+"${args[@]}"} || rc=$?
# 4: one country had more than approved; the others' move still publishes.
[ "$rc" -eq 0 ] || [ "$rc" -eq 4 ] || exit "$rc"
python3 tools/db_state.py --push || rc=1
exit $rc
