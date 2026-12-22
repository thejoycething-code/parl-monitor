#!/bin/bash
# Employment Tribunal and EAT decisions back to 2017, and the courts' stricter
# gate over the UK rulings already held (22 December 2026, Chris: "no records
# ... for employment tribunals ... The matching is also loose"), BY HAND on the
# Mac Mini. The Sunday pull's reader (tools/uk_tribunals.py) with an early
# start: some 7,000 decisions in its lanes, their words in GOV.UK's search
# replies (no PDF). Then tools/regate_courts.py re-reads the Scottish and NI
# rulings held as ours and narrows the Find Case Law judgments by their terms.
# Re-running is safe: held decisions are skipped.
#
#   cd ~ && JOB_TIMEOUT=21600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     uk-tribunals-backfill >> ~/runner/logs/uk-tribunals-backfill.log 2>&1 &
#
#     UK_TRIBUNALS_SINCE    first publication date (default 2016-01-01, for the Upper Tribunal)
#     UK_TRIBUNALS_SECONDS  the reader's clock (default 14400)
#     UK_COURTS_REGATE      0 to skip the re-gate (default 1)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool courtsgovuk
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK tribunals backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/uk_tribunals.py --since "${UK_TRIBUNALS_SINCE:-2016-01-01}" \
  --budget-seconds "${UK_TRIBUNALS_SECONDS:-14400}"
case $? in
  0) ;;
  3) echo "  [gap] uk-tribunals recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
if [ "${UK_COURTS_REGATE:-1}" = "1" ]; then
  python3 tools/regate_courts.py || rc=1
fi
# Narrow the held decisions by their stored terms (the gate's dropped terms, 22 Dec 2026).
python3 tools/uk_tribunals.py --regate || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
