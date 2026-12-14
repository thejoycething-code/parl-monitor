#!/bin/bash
# Venezuela's Sala Constitucional rulings held by the Wayback Machine, on the
# Mac Mini, BY HAND (14 December 2026, gap filling): tools/ve_rulings.py reads
# the archive's index and each captured ruling (about 2,900, 2000 to 2026).
# The Latam monthly reads new captures.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ve-rulings-backfill >> ~/runner/logs/ve-rulings-backfill.log 2>&1 &
#
#     MINUTES   clock for the reading (default 180)
#
# Newest first, and a ruling read is not read again: run it until the log says
# 0 still to read. Collects OUTSIDE the writers' lock (tools/mini_run.sh step
# 0c): in a lane of its own, on a copy of the store; the lock only to merge
# and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the monthly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Venezuela rulings backfill}"
export PYTHONUNBUFFERED=1
MINUTES="${MINUTES:-180}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/ve_rulings.py --all --max 4000 --budget-seconds $(( MINUTES * 60 )) || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ve-rulings history: some rulings unreadable; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
