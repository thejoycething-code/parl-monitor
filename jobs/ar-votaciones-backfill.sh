#!/bin/bash
# Argentine Diputados roll calls from the Chamber's own vote pages on the Mac
# Mini, BY HAND (18 December 2026): tools/ar_wayback_votes.py --live asks
# votaciones.hcdn.gob.ar/votacion/<id> for every id no route holds, from May
# 2019 on (chiefly 2021-23, which ArgentinaDatos holds thinly), robots.txt and
# its Crawl-delay kept, 5 s apart. Only while the HCDN hold is off; a refusal
# or bot page stops the run. AR4: the Mini only, never a Claude session.
# Exit 3 means ids remain or gaps; what was read is saved. Run again until 0 left.
#
#   cd ~ && JOB_TIMEOUT=10800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-votaciones-backfill >> ~/runner/logs/ar-votaciones-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina votaciones backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 -m src.hcdn_hold || r=$?
if [ "$r" -eq 0 ]; then
  echo "ar-votaciones-backfill: the HCDN hold is on (bot challenge); nothing asked"
else
  r=0
  python3 tools/ar_wayback_votes.py --live --max-pages 2000 --budget-seconds 9000 || r=$?
  if [ "$r" -eq 3 ]; then echo "  [gap] ar-votaciones: ids remain or gaps; what it read is saved"
  elif [ "$r" -ne 0 ]; then rc=$r; fi
fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
