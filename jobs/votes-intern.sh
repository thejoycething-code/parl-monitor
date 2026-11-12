#!/bin/bash
# Store the vote tables as numbers, ONCE, BY HAND on the Mac Mini (12 November
# 2026, Chris's efficiency list item 5: "Build 5"). Not scheduled: no plist,
# no workflow. tools/votes_intern.py converts each table in
# src/vote_intern.SPECS (Italy's it_votes first) in one transaction, every
# row checked back through the view, then VACUUMs; then the store is
# published. Readers and writers are unchanged: the old name is a view.
# A store writer like any other: it holds mini_run.sh's lock, so it queues
# behind whatever job is running. Idempotent: a second run converts nothing.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh votes-intern \
#     >> ~/runner/logs/votes-intern.log 2>&1 &
set -eo pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Votes intern}"
export PYTHONUNBUFFERED=1
python3 tools/votes_intern.py --dry-run
python3 tools/votes_intern.py
python3 tools/db_state.py --push
