#!/bin/bash
# Spain's regional parliaments: bills and motions from back issues of BOPARL,
# the monthly bulletin of the Centro de Estudios Políticos y Constitucionales
# (tools/es_regions.py --sources boparl), BY HAND on the Mac Mini (11 December
# 2026). The Spain weekly reads each new issue after this (jobs/es-weekly.sh).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh es-boparl-backfill \
#     >> ~/runner/logs/es-boparl-backfill.log 2>&1 &
#
#     BOPARL_MONTHS   how many issues back (default 24; issues before 2024-12
#                     print the parliaments' names as pictures and are gaps)
#
# About half a minute an issue. Every row is marked as already known, so none
# shows as new in an edition.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain BOPARL backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/es_regions.py --sources boparl --boparl-months "${BOPARL_MONTHS:-24}"
case $? in
  0) ;;
  3) echo "  [gap] some issues were not read (lines above); the rest stand. Not a failure." ;;
  *) rc=1 ;;
esac
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
