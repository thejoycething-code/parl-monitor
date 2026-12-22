#!/bin/bash
# Spain's regional deputies of the earlier legislatures since January 2022 (current=0), then every stored
# regional speech's speaker linked to one deputy (tools/esr_members_prev.py), BY HAND on the Mac Mini
# (22 December 2026). About forty requests; the link step is offline.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh esr-prev-members-backfill \
#     >> ~/runner/logs/esr-prev-members-backfill.log 2>&1 &
#
#     ESRP_ONLY   comma-separated regions (es-ar,es-cl); default every region
#     ESRP_LINK   1: link speeches only, no network
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain regional earlier deputies backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
args=()
[ -n "${ESRP_ONLY:-}" ] && args+=(--only "$ESRP_ONLY")
[ "${ESRP_LINK:-}" = "1" ] && args+=(--link)
python3 tools/esr_members_prev.py "${args[@]}"
case $? in
  0) ;;
  3) echo "  [gap] some sources gave no rows (lines above); the rest stand. Not a failure." ;;
  *) rc=1 ;;
esac
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
