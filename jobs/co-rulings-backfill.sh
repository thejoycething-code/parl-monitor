#!/bin/bash
# Colombia's Constitutional Court rulings since 2010, on the Mac Mini, BY HAND
# (13 December 2026, gap filling): tools/co_rulings.py reads the open list of
# every ruling (11,930 since 2010) and the top of each one's page for the
# Court's own subject headings. The Colombia weekly reads the new ones.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     co-rulings-backfill >> ~/runner/logs/co-rulings-backfill.log 2>&1 &
#
#     SINCE     the oldest ruling read (default 2010-01-01)
#     MINUTES   clock for the reading (default 150)
#
# Newest first, and a ruling read is not read again: run it until the log says
# 0 still to read. Collects OUTSIDE the writers' lock (tools/mini_run.sh step
# 0c): in a lane of its own, on a copy of the store; the lock only to merge
# and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Colombia rulings backfill}"
export PYTHONUNBUFFERED=1
SINCE="${SINCE:-2010-01-01}"
[[ "$SINCE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "SINCE must be YYYY-MM-DD, not '$SINCE'"; exit 2; }
MINUTES="${MINUTES:-150}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/co_rulings.py --since "$SINCE" --max 20000 --budget-seconds $(( MINUTES * 60 )) || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] co-rulings history: some rulings unreadable; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
