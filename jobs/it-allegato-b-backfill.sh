#!/bin/bash
# The Camera dei Deputati's questions of 2008 to now from the Allegato B of
# its sittings, on the Mac Mini, BY HAND (13 December 2026, gap filling;
# tools/it_allegato_b.py): dati.camera.it, the weekly's source, is down. A run
# resumes: a sitting read before is not asked for again.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     it-allegato-b-backfill >> ~/runner/logs/it-allegato-b-backfill.log 2>&1 &
#
#     LEGS      legislatures, in order (default "19 18 17 16")
#     MINUTES   clock for the reading (default 160)
#
# Run it until no line says "Some left". A refusal from documenti.camera.it
# ends the run: do not start it again the same day.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c).
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Italy questions backfill}"
export PYTHONUNBUFFERED=1
MINUTES="${MINUTES:-160}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
LEGS="${LEGS:-19 18 17 16}"
python3 tools/raw_state.py --pull || exit 1
rc=0
until=$(( $(date +%s) + MINUTES * 60 ))
for leg in $LEGS; do
  left=$(( until - $(date +%s) ))
  [ "$left" -gt 60 ] || { echo "  [gap] it-allegato-b $leg: the clock ran out; run this job again"; break; }
  r=0
  python3 tools/it_allegato_b.py --legislature "$leg" --budget-seconds "$left" || r=$?
  if [ "$r" -eq 3 ]; then echo "  [gap] it-allegato-b $leg: sittings left to read or gaps; what it read is saved"
  elif [ "$r" -ne 0 ]; then rc=$r; break; fi
done
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
