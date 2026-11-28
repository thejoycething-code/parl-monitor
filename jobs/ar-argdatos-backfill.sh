#!/bin/bash
# Diputados roll calls from ArgentinaDatos on the Mac Mini, BY HAND (27 November
# 2026, Chris: "run ar_argdatos on the Mini now"): tools/ar_argdatos.py alone,
# the read the Argentina weekly also runs (jobs/ar-weekly.sh), without the
# weekly's other steps or its edition. About 18 requests to
# api.argentinadatos.com (the roster, then one per year since 2010, 5 s apart);
# never hcdn.gob.ar. Exit 3 is gaps, said in the log; what was read is saved.
#
#   cd ~ && JOB_TIMEOUT=3600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-argdatos-backfill >> ~/runner/logs/ar-argdatos-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina Diputados backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/ar_argdatos.py || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-argdatos recorded gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
r=0
python3 tools/ar_votaciones_ds.py || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-votaciones-ds recorded gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
