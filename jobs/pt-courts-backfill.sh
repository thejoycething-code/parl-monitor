#!/bin/bash
# Portugal's Tribunal Constitucional 2010-2025 (16 December 2026, thread
# "Close and merge more data gaps"): pt_rulings began in January 2026. Every
# acórdão is registered from the hundred-index pages, then the Plenário's are
# read (abstract and preventive review), newest first. The host answers 429
# to anything faster than one request every 30 s, so this is slow: about an
# hour of index pages, then ~800 rulings (about 7 hours). A 429 ends the run
# with a gap; a re-run continues (indexed years and read rulings are kept).
#
#   cd ~ && JOB_TIMEOUT=30000 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     pt-courts-backfill >> ~/runner/logs/pt-courts-backfill.log 2>&1 &
#
#     PT_COURTS_YEARS    first-last (default 2010-2025)
#     PT_COURTS_SECONDS  the reader's clock (default 27000)
#
# Its own lane pool: the courts lane is busy for days, and this host is read
# by nothing else in it. Not alongside pt-weekly's court step (same host).
# mini_run: collect-outside-lock
# mini_run: lane-pool ptcourts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Portugal courts backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/pt_courts.py --history "${PT_COURTS_YEARS:-2010-2025}" \
  --budget-seconds "${PT_COURTS_SECONDS:-27000}"
case $? in
  0) ;;
  3) echo "  [gap] pt-courts history recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
