#!/bin/bash
# Argentine Senate roll calls 2010 to 2021 on the Mac Mini, BY HAND (13 December
# 2026, gaps thread under Chris's "keep going closing gaps"): tools/ar_rollcalls.py's
# Senate step alone. The Argentina weekly walks back one Senate year per Saturday
# within its 45-minute budget (2022 read on 12 December), which would take until
# March to reach 2010 (SENATE_FIRST_YEAR). This reads the unread years in one long
# run; a year whose every listed acta is stored is marked and never asked again,
# so a run cut short resumes where it stopped. www.senado.gob.ar only; never
# hcdn.gob.ar (--no-hcdn: no register, no votaciones knock). Exit 3 is gaps.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-senate-backfill >> ~/runner/logs/ar-senate-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina Senate backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
years=()
for y in $(seq 2021 -1 2010); do years+=("$y"); done
python3 tools/ar_rollcalls.py --no-hcdn --no-members --no-proyectos \
  --budget-seconds "${AR_SENATE_BUDGET:-12000}" --years "${years[@]}" || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-rollcalls recorded gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
