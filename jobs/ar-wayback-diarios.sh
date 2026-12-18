#!/bin/bash
# The Cámara de Diputados' speeches, 2010 on, from the Wayback Machine's copies
# of its Diario de Sesiones (tools/ar_wayback_diarios.py; 16 December 2026, gaps
# push under Chris's "Close gaps for another 2 hours"). Only web.archive.org is
# asked, never an hcdn host (Chris, 5 December 2026: Wayback copies allowed).
# Each sitting read is marked in ar_record_reads, so a run cut short resumes.
# Exit 3 is gaps.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-wayback-diarios >> ~/runner/logs/ar-wayback-diarios.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina Diputados diarios backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/ar_wayback_diarios.py --live-fallback --recent --max-docs "${AR_DIARIOS_MAX:-400}" \
  --budget-seconds "${AR_DIARIOS_BUDGET:-12000}" || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-wayback-diarios recorded gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
