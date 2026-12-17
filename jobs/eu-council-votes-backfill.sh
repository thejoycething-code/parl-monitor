#!/bin/bash
# How each EU government voted in the Council, 2009 to May 2023, on acts on
# our ground (17 December 2026, thread "Close EU and UN data gaps"): the store
# held no Council votes; consilium.europa.eu answers a browser check and the
# dataset was discontinued, so the last copy is read from the Wayback Machine
# (8 MB zip). Re-running is safe (upserts).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     eu-council-votes-backfill >> ~/runner/logs/eu-council-votes-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool euparltrack
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU Council votes backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/eu_council_votes.py
case $? in
  0) ;;
  3) echo "  [gap] eu-council recorded a gap (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
