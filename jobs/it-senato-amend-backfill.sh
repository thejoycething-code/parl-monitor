#!/bin/bash
# The Italian Senate's amendment texts of legislatures 13 to 18, on the Mac
# Mini, BY HAND (21 December 2026; tools/it_senato_amendments.py): about
# 1,600 Senate votes of legislatures 16 to 18 were judged unclear for want of
# the amendment's text, and the weekly reads 30 acts and 2,500 files at most
# in five minutes. This reads every act a Senate vote with a verdict names,
# with a larger budget. A run resumes: a file read before is never fetched
# again, an act read in full is skipped until it falls due.
#
#   cd ~ && JOB_TIMEOUT=10800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     it-senato-amend-backfill >> ~/runner/logs/it-senato-amend-backfill.log 2>&1 &
#
#     MINUTES    clock for the reading (default 150)
#     MAX_FILES  raw files at most (default 40000)
#     MAX_API    GitHub API requests at most (default 50; anonymous limit 60 an hour)
#
# Run it until no line says "left for the next run". The verdicts' judge then
# offers the votes again ("judged without text that now has text").
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c).
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Italy Senate amendments backfill}"
export PYTHONUNBUFFERED=1
MINUTES="${MINUTES:-150}"
MAX_FILES="${MAX_FILES:-40000}"
MAX_API="${MAX_API:-50}"
for v in MINUTES MAX_FILES MAX_API; do
  [[ "${!v}" =~ ^[0-9]+$ ]] || { echo "$v must be a number, not '${!v}'"; exit 2; }
done
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/it_senato_amendments.py --budget-seconds $(( MINUTES * 60 )) --max-files "$MAX_FILES" \
  --max-api "$MAX_API" || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] it-senato-amend-backfill: acts left or gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
