#!/bin/bash
# Tasmanian divisions from the Wayback Machine on the Mac Mini, BY HAND
# (2 December 2026, Chris: "Do 1 through 5", Tasmania from Wayback copies while
# the Parliament's hosts are closed to us): tools/au_tas_wayback.py, which asks
# web.archive.org only (CDX index, then each archived Votes and Proceedings PDF
# or Hansard Word file once, 5 s apart); never a parliament.tas.gov.au host.
# Up to 120 files a run; exit 3 means files remain or gaps, and what was read
# is saved. Run it again until it says 0 left.
#
#   cd ~ && JOB_TIMEOUT=10800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     au-tas-wayback-backfill >> ~/runner/logs/au-tas-wayback-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Tasmania Wayback backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/au_tas_wayback.py --budget-seconds 9000 || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] au-tas-wayback: files remain or gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
