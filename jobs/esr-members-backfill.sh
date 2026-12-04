#!/bin/bash
# Spain's regional deputies and their parties (tools/esr_members.py), BY HAND on
# the Mac Mini (4 December 2026): the first read, so clips from the YouTube
# chambers, the Madrid and Basque links and Canarias show the party at once.
# The Spain weekly reads them every week after this (jobs/es-weekly.sh).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh esr-members-backfill \
#     >> ~/runner/logs/esr-members-backfill.log 2>&1 &
#
# About fifteen requests, one at a time; the raw archive, then the store.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain regional deputies backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/esr_members.py
case $? in
  0) ;;
  3) echo "  [gap] some regions were not read (lines above); their stored rows stand. Not a failure." ;;
  *) rc=1 ;;
esac
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
