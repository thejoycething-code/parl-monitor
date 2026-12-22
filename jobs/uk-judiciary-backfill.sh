#!/bin/bash
# Judgments the Courts and Tribunals Judiciary publishes on its own site,
# back to 2019 (22 December 2026: the courts of England and Wales before the
# Find Case Law sweep began in September 2026; Open Government Licence, so no
# National Archives licence is needed), BY HAND on the Mac Mini. The Sunday
# pull's reader (tools/uk_judiciary.py) with an early start: about 10,400
# judgments; short pages are read from their PDF. Re-running is safe: held
# judgments are skipped. Ends with a re-gate of what it holds.
#
#   cd ~ && JOB_TIMEOUT=21600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     uk-judiciary-backfill >> ~/runner/logs/uk-judiciary-backfill.log 2>&1 &
#
#     UK_JUD_SINCE    first publication date (default 2019-01-01)
#     UK_JUD_SECONDS  the reader's clock (default 19800)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool judiciary
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK judiciary judgments backfill}"
export PYTHONUNBUFFERED=1
# HELD (22 December 2026): the Open Justice Licence says it covers court
# judgments "in which Crown copyright subsists", wherever published, and needs
# a separate licence for computational analysis; judiciary.uk's own OGL notice
# is "unless otherwise indicated". Runs only once the National Archives
# licence Chris applied for is granted: UK_JUD_LICENSED=1.
if [ "${UK_JUD_LICENSED:-${FCL_LICENSED:-0}}" != 1 ]; then
  echo "uk-judiciary-backfill is held until the Find Case Law licence is granted (UK_JUD_LICENSED=1)."
  exit 0
fi
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/uk_judiciary.py --since "${UK_JUD_SINCE:-2019-01-01}" --budget-seconds "${UK_JUD_SECONDS:-19800}"
case $? in
  0) ;;
  3) echo "  [gap] uk-judiciary recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/uk_judiciary.py --regate || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
