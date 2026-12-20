#!/bin/bash
# Spain's regional parliaments' plenary speeches on our ground (tools/esr_chamber.py), BY HAND on
# the Mac Mini (11 December 2026): every Diario of the current legislatures the readers reach.
# Several hours: about two hundred PDFs and Canarias' 50 MB JSON, one request at a time.
# The Spain weekly reads what is new every week after this (jobs/es-weekly.sh), but in five minutes;
# so this also runs every Saturday at 11:00 London with no ESRC_ONLY: every weekly reader, plenaries and
# committees, up to 40 Diarios each (ops/launchd/net.citizengo.parlmonitor.esr-chamber-backfill.plist).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh esr-chamber-backfill \
#     >> ~/runner/logs/esr-chamber-backfill.log 2>&1 &
#
# ESRC_ONLY=pv reads some parliaments only; ESRC_SECONDS the time to collect.
#
# The raw archive, then the store.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain regional speeches backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/esr_chamber.py --max-docs "${ESRC_DOCS:-200}" --budget-seconds "${ESRC_SECONDS:-12600}" ${ESRC_ONLY:+--only "$ESRC_ONLY"}
case $? in
  0) ;;
  3) echo "  [gap] some Diarios were not read or are left (lines above); run it again. Not a failure." ;;
  *) rc=1 ;;
esac
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
