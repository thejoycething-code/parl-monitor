#!/bin/bash
# Argentine Diputados roll calls from the Wayback Machine on the Mac Mini, BY
# HAND (5 December 2026, Chris: "fetch Wayback copies of HCDN vote pages"):
# tools/ar_wayback_votes.py, which asks web.archive.org only (CDX index, then
# each archived votaciones.hcdn.gob.ar/votacion/<id> page no other route holds,
# 5 s apart); never an hcdn.gob.ar host (AR4). Up to 1000 pages a run; exit 3
# means pages remain or gaps, and what was read is saved. Run it again until it
# says 0 left.
#
#   cd ~ && JOB_TIMEOUT=10800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-wayback-votes-backfill >> ~/runner/logs/ar-wayback-votes-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina Wayback votes backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
# First the actas the Chamber emails us (data/ar/hcdn-supplied; no network but
# the deputies list on raw.githubusercontent.com): tools/ar_hcdn_supplied.py.
r=0
python3 tools/ar_hcdn_supplied.py || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-hcdn-supplied: a file could not be read"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# Then Data CP's nominal votes (data/ar/datacp, CC BY 4.0; no network but the
# same deputies list): tools/ar_datacp.py.
r=0
python3 tools/ar_datacp.py || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-datacp: a file could not be read"
elif [ "$r" -ne 0 ]; then rc=$r; fi
r=0
python3 tools/ar_wayback_votes.py --budget-seconds 9000 || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-wayback-votes: pages remain or gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
