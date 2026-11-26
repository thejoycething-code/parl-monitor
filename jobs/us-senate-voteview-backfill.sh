#!/bin/bash
# The Senate roll calls the store lacks, from Voteview, on the Mac Mini, BY
# HAND (26 November 2026): tools/us_senate_voteview.py, three archived files a
# Congress; a roll is stored only where the store holds none, record_source
# 'voteview', never over a Record-sourced row, never a delete.
#
#   cd ~ && VV_CONGRESSES="118 117 116 115 114 113 112 111" JOB_TIMEOUT=3600 nohup \
#     ~/runner/parl-monitor/tools/mini_run.sh us-senate-voteview-backfill \
#     >> ~/runner/logs/us-senate-voteview-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US Senate Voteview}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
args=()
for c in ${VV_CONGRESSES:-118 117 116 115 114 113 112 111}; do args+=(--congress "$c"); done
rc=0
python3 tools/us_senate_voteview.py "${args[@]}" || rc=$?
# Exit 1: a Congress's files were not read; 3: rolls left as gaps. Both said in the log.
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
