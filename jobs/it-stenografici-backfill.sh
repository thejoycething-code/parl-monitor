#!/bin/bash
# The Camera dei Deputati's roll calls of 2008 to 2018 from its printed
# sitting records, on the Mac Mini, BY HAND (11 December 2026, gap filling;
# tools/it_stenografici.py). A run resumes: a sitting read before is not
# asked for again.
#
#   cd ~ && JOB_TIMEOUT=10800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     it-stenografici-backfill >> ~/runner/logs/it-stenografici-backfill.log 2>&1 &
#
#     LEGS      legislatures, in order (default "17 16"; "18" for the
#               18th's June 2021 to September 2022, held nowhere else)
#     MINUTES   clock for the reading (default 160)
#     SITTINGS  only these, read again if held: "16:10,674 17:320,774"
#               (after a parser fix; LEGS is then not used)
#
# Run it until no line says "Some left". A refusal from documenti.camera.it
# ends the run: do not start it again the same day.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c).
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Italy sitting records backfill}"
export PYTHONUNBUFFERED=1
MINUTES="${MINUTES:-160}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
LEGS="${LEGS:-17 16}"
SITTINGS="${SITTINGS:-}"
for part in $SITTINGS; do
  [[ "$part" =~ ^1[678]:[0-9]+(,[0-9]+)*$ ]] || { echo "SITTINGS must look like 16:10,674, not '$part'"; exit 2; }
done
python3 tools/raw_state.py --pull || exit 1
rc=0
until=$(( $(date +%s) + MINUTES * 60 ))
for part in ${SITTINGS:-$LEGS}; do
  leg="${part%%:*}"
  only=(); [ "$part" = "$leg" ] || only=(--sittings "${part#*:}")
  left=$(( until - $(date +%s) ))
  [ "$left" -gt 60 ] || { echo "  [gap] it-stenografici $leg: the clock ran out; run this job again"; break; }
  r=0
  python3 tools/it_stenografici.py --legislature "$leg" --budget-seconds "$left" "${only[@]+"${only[@]}"}" || r=$?
  if [ "$r" -eq 3 ]; then echo "  [gap] it-stenografici $leg: sittings left to read or gaps; what it read is saved"
  elif [ "$r" -ne 0 ]; then rc=$r; fi
done
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
