#!/bin/bash
# Portugal's Tribunal Constitucional, past years (16 December 2026, thread
# "Find routes around Hungary's block"): pt_rulings began in 2026. For each
# year, tools/pt_courts.py --year registers its acórdãos and reads its
# Plenário rulings (about 60 a year) at the Court's pace (one request per 30
# s). Re-running is safe: a year already listed goes straight to reading, and
# read rulings are never asked again.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     pt-courts-backfill >> ~/runner/logs/pt-courts-backfill.log 2>&1 &
#
#     PT_COURTS_YEARS    the years, newest first (default 2025 down to 2010)
#     PT_COURTS_SECONDS  each year's reading budget (default 2400)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Portugal courts backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
for y in ${PT_COURTS_YEARS:-$(seq 2025 -1 2010)}; do
  python3 tools/pt_courts.py --year "$y" --budget-seconds "${PT_COURTS_SECONDS:-2400}"
  case $? in
    0) ;;
    3) echo "  [gap] pt-courts $y: gaps or rulings left for the next run; publishing what it stored." ;;
    *) echo "  [gap] pt-courts $y failed"; rc=1 ;;
  esac
done
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
