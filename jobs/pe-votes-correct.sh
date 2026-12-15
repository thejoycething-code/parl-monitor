#!/bin/bash
# Peru's listed vote positions put right from their sheets, on the Mac Mini,
# BY HAND (15 December 2026; src/pe_votes_corrections.py). No vote is deleted.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     pe-votes-correct >> ~/runner/logs/pe-votes-correct.log 2>&1 &
#
#     RESTORE   1: put every row back as it was instead
#
# No network and no raw files, so it runs under the writers' lock, not in a lane.
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Peru votes corrections}"
export PYTHONUNBUFFERED=1
args=()
[ "${RESTORE:-0}" = 1 ] && args+=(--restore)
python3 tools/pe_votes_correct.py ${args[@]+"${args[@]}"} || exit $?
python3 tools/db_state.py --push
