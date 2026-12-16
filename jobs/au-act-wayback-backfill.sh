#!/bin/bash
# ACT Legislative Assembly divisions 2010 on from the Wayback Machine on the
# Mac Mini, BY HAND (16 December 2026, the gap push): the Assembly's Hansard
# host answers the Mini an Azure gateway 403, so tools/au_act_wayback.py asks
# web.archive.org only (CDX index, then each archived day PDF once, 5 s
# apart), as the Tasmania backfill does; never an act.gov.au host.
# Up to 150 files a run; exit 3 means files remain or gaps, and what was read
# is saved. Run it again until it says 0 left.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     au-act-wayback-backfill >> ~/runner/logs/au-act-wayback-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-ACT Wayback backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/au_act_wayback.py --budget-seconds 12600 || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] au-act-wayback: files remain or gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
