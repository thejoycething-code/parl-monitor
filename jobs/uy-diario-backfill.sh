#!/bin/bash
# Uruguay's vote totals back to 2020 from the Cámara's Diarios de Sesiones, on
# the Mac Mini, BY HAND (13 December 2026, gap filling): the weekly reads the
# newest Diarios of the L legislature only; this reads the XLIX's too (283:
# February 2020 to February 2025), newest first. The index also lists 304 of
# 2014 to January 2020, whose files the Cámara's site no longer holds (six
# asked on 13 December 2026, six 404s). Totals only: Uruguay records no names
# (docs/uruguay-scope.md, finding 2).
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     uy-diario-backfill >> ~/runner/logs/uy-diario-backfill.log 2>&1 &
#
#     SINCE     the oldest sitting read (default 2020-02-15)
#     MINUTES   clock for the reading (default 150)
#
# A Diario read is not read again: run it until the log says 0 still to read.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Uruguay Diarios backfill}"
export PYTHONUNBUFFERED=1
SINCE="${SINCE:-2020-02-15}"
[[ "$SINCE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "SINCE must be YYYY-MM-DD, not '$SINCE'"; exit 2; }
MINUTES="${MINUTES:-150}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/uy_diario.py --since "$SINCE" --max 1000 --budget-seconds $(( MINUTES * 60 )) || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] uy-diario history: some Diarios unreadable; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
