#!/bin/bash
# Spain's regional laws: every autonomous community's act in section I of back
# issues of the BOE (tools/es_regions.py --boe-from), BY HAND on the Mac Mini
# (22 December 2026). The Spain weekly reads each new issue after this
# (jobs/es-weekly.sh); the backfill never moves the weekly's pointer.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh es-boe-backfill \
#     >> ~/runner/logs/es-boe-backfill.log 2>&1 &
#
#     BOE_FROM      the first issue date (default 2022-01-01)
#     BOE_TO        the last (default yesterday)
#     BOE_SECONDS   the run's time budget (default 3000); a run that meets it
#                   is run again and resumes after the last issue it read
#
# About a second an issue (the BOE's open-data summary, one JSON per day).
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain BOE regional laws backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
args=(--sources boe --boe-from "${BOE_FROM:-2022-01-01}" --budget-seconds "${BOE_SECONDS:-3000}")
[ -n "${BOE_TO:-}" ] && args+=(--boe-to "$BOE_TO")
python3 tools/es_regions.py "${args[@]}"
case $? in
  0) ;;
  3) echo "  [gap] some issues were not read or are left (lines above); run it again. Not a failure." ;;
  *) rc=1 ;;
esac
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
