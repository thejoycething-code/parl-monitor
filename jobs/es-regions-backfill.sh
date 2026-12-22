#!/bin/bash
# Spain's regional parliaments: one or more of the Spain weekly's bill and motion
# sources (tools/es_regions.py --sources) read again, BY HAND on the Mac Mini,
# when the weekly's budget ran out before them (22 December 2026: the Basque
# Parliament's list was last read on 2 October).
#
#   cd ~ && ES_SOURCES=pv nohup ~/runner/parl-monitor/tools/mini_run.sh es-regions-backfill \
#     >> ~/runner/logs/es-regions-backfill.log 2>&1 &
#
#     ES_SOURCES   comma-separated, as es_regions.py --sources takes them (required)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain regional bills backfill}"
export PYTHONUNBUFFERED=1
[ -n "${ES_SOURCES:-}" ] || { echo "ES_SOURCES is required (e.g. ES_SOURCES=pv)"; exit 1; }
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/es_regions.py --sources "$ES_SOURCES" --budget-seconds 3000
case $? in
  0) ;;
  3) echo "  [gap] some sources were not read (lines above); the rest stand. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
