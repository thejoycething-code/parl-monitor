#!/bin/bash
# Senedd Fourth Assembly speeches (2011 to May 2016) from Wayback Machine
# copies of the Record of Proceedings XML (14 December 2026, thread "Fill all
# remaining UK gaps"), BY HAND on the Mac Mini, once.
#
#   cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh sd-wayback-backfill \
#     >> ~/runner/logs/sd-wayback-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool wayback
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Senedd Wayback backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/sd_speeches_wayback.py --budget-seconds "${SD_WAYBACK_SECONDS:-5400}"
case $? in
  0) ;;
  3) echo "  [gap] sd-wayback recorded gaps; publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
# Written questions before Nov 2017 from the old site's archived day pages (15 Dec 2026)
python3 tools/sd_waq_wayback.py --budget-seconds "${SD_WAQ_SECONDS:-3600}"
case $? in
  0) ;;
  3) echo "  [gap] sd-waq-wayback recorded gaps; publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
