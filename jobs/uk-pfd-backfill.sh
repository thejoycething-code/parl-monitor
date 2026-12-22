#!/bin/bash
# Coroners' prevention of future deaths reports back to 2013 (22 December
# 2026: deaths after pills-by-post abortions, at gender clinics and in assisted
# suicides abroad reach a coroner's Regulation 28 report), BY HAND on the Mac
# Mini. The Sunday pull's reader (tools/uk_pfd.py) with an early start: about
# 6,600 reports from the Judiciary's WordPress API; reports before about 2025
# carry only a header there, so their PDF is read (about 4,000). Re-running is
# safe: held reports are skipped.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     uk-pfd-backfill >> ~/runner/logs/uk-pfd-backfill.log 2>&1 &
#
#     UK_PFD_SINCE    first publication date (default 2013-01-01)
#     UK_PFD_SECONDS  the reader's clock (default 12600)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool judiciary
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK coroners backfill}"
export PYTHONUNBUFFERED=1
# HELD (22 December 2026): the Open Justice Licence also names "information
# produced for the administration of justice" in which Crown copyright
# subsists, which may take in coroners' reports. Runs only once the National
# Archives licence Chris applied for is granted: UK_PFD_LICENSED=1.
if [ "${UK_PFD_LICENSED:-${FCL_LICENSED:-0}}" != 1 ]; then
  echo "uk-pfd-backfill is held until the Find Case Law licence is granted (UK_PFD_LICENSED=1)."
  exit 0
fi
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/uk_pfd.py --since "${UK_PFD_SINCE:-2013-01-01}" --budget-seconds "${UK_PFD_SECONDS:-12600}"
case $? in
  0) ;;
  3) echo "  [gap] uk-pfd recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
