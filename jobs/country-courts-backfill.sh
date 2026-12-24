#!/bin/bash
# Constitutional and supreme court rulings back to 2010 for the country
# editions (15 December 2026, thread "Close and merge more data gaps"): every
# <cc>_rulings table was seeded 120 days back when its reader was switched on,
# so most start in mid-2026. Some readers can read their court's whole list
# from an early --since: Belgium's Constitutional Court (2,623 judgments since
# 2012 in a dry run, 218 on our ground) and Slovakia's (108, 2). Re-running is
# safe: the store upserts by ruling key. Austria's reader stops after ten pages
# of Rechtssätze a window (994 since 2012 in a dry run, 37 on our ground), so
# it is walked a half-year at a time with --until (156 in Jan-Jun 2015).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     country-courts-backfill >> ~/runner/logs/country-courts-backfill.log 2>&1 &
#
#     COURTS_CC      the countries (default "be sk fr"; France reads the DILA's full
#                    CONSTIT dump: 3,542 decisions since 2010, 63 on our ground)
#     COURTS_SINCE   first date (default 2010-01-01)
#     COURTS_NL_YEARS  the Netherlands' years, a quarter a read (default 2010-2026;
#                      empty to skip): Rechtspraak answers at most 1,000 a request
#                      (669 in Jan-Mar 2012, 13 on our ground)
#     COURTS_HR_YEARS  Croatia's years, a year a read with no issue cap (default
#                      2010-2025; empty to skip): Narodne novine, 81 decisions in 2015
#     COURTS_IT      1 to read Italy's Corte costituzionale from its open data
#                    (tools/it_court_od.py: 4,723 pronunce since 2010, 186 on our
#                    ground in a dry run; default 1, empty to skip)
#     COURTS_PAGED   countries whose reader walks a listing back page by page,
#                    read with COURTS_PAGE_CAP=2000 so the walk ends at the start
#                    date, not the weekly cap (default "pl ar br"; empty to skip)
#     COURTS_AT_YEARS  Austria's years, a half-year a read (default 2010-2026;
#                      empty to skip)
#     COURTS_BUDGET  seconds each COURTS_CC reader may read before it stops and
#                    stores what it has (default none). 24 December 2026: Germany's
#                    host answered for eight minutes, then hung every connect, and
#                    the job's 6 h timeout killed the reader before it returned its
#                    rows, so the 75 decisions it had fetched were never stored.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Country courts backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
for cc in ${COURTS_CC:-be sk fr}; do
  python3 tools/country_courts.py "$cc" --since "${COURTS_SINCE:-2010-01-01}" \
    ${COURTS_BUDGET:+--budget-seconds "$COURTS_BUDGET"}
  case $? in
    0) ;;
    3) echo "  [gap] $cc-courts recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
    *) echo "  [gap] $cc-courts failed"; rc=1 ;;
  esac
done
for y in ${COURTS_AT_YEARS-$(seq 2010 2026)}; do
  for half in "01-01 06-30" "07-01 12-31"; do
    set -- $half
    python3 tools/country_courts.py at --since "$y-$1" --until "$y-$2"
    case $? in
      0) ;;
      3) echo "  [gap] at-courts $y-$1: gaps recorded; publishing what it stored." ;;
      *) echo "  [gap] at-courts $y-$1 failed"; rc=1 ;;
    esac
  done
done
for cc in ${COURTS_PAGED-pl ar br}; do
  COURTS_PAGE_CAP=2000 python3 tools/country_courts.py "$cc" --since "${COURTS_SINCE:-2010-01-01}" \
    --budget-seconds 3600
  case $? in
    0) ;;
    3) echo "  [gap] $cc-courts recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
    *) echo "  [gap] $cc-courts failed"; rc=1 ;;
  esac
done
if [ -n "${COURTS_IT-1}" ]; then
  python3 tools/it_court_od.py --since "${COURTS_SINCE:-2010-01-01}"
  case $? in
    0) ;;
    3) echo "  [gap] it-courts open data: gaps recorded; publishing what it stored." ;;
    *) echo "  [gap] it-courts open data failed"; rc=1 ;;
  esac
fi
for y in ${COURTS_NL_YEARS-$(seq 2010 2026)}; do
  for q in "01-01 03-31" "04-01 06-30" "07-01 09-30" "10-01 12-31"; do
    set -- $q
    python3 tools/country_courts.py nl --since "$y-$1" --until "$y-$2"
    case $? in
      0) ;;
      3) echo "  [gap] nl-courts $y-$1: gaps recorded; publishing what it stored." ;;
      *) echo "  [gap] nl-courts $y-$1 failed"; rc=1 ;;
    esac
  done
done
for y in ${COURTS_HR_YEARS-$(seq 2010 2025)}; do
  HR_COURTS_MAX_ISSUES=400 python3 tools/country_courts.py hr --since "$y-01-01" --until "$y-12-31"
  case $? in
    0) ;;
    3) echo "  [gap] hr-courts $y: gaps recorded; publishing what it stored." ;;
    *) echo "  [gap] hr-courts $y failed"; rc=1 ;;
  esac
done
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
