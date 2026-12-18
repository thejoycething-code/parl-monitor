#!/bin/bash
# Commons select committee oral evidence of 2010-13 (18 December 2026, thread
# "Fill all remaining UK gaps"), BY HAND on the Mac Mini. The Committees API
# holds little before late 2013; the old pages are on publications.parliament.uk
# behind a bot check, so they are read ONLY from Internet Archive copies
# (Chris, 18 Dec 2026: "use Internet archive for now on the old committee
# evidence"), by tools/uk_oral_evidence_wayback.py. Never fetch the live host.
# Re-running skips pages already read (uk_oral_evidence_reads).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh uk-oral-evidence-wayback-backfill \
#     >> ~/runner/logs/uk-oral-evidence-wayback-backfill.log 2>&1 &
#
#     UK_OEW_SECONDS   time budget (default 18000)
#     UK_OEW_REDO_EMPTY=1  read again sessions read with no Member turns (after a reader fix)
#     UK_OEW_CDX       comma list of saved CDX listing files (default: ask the Wayback index)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish. Every
# fetch is archive=False, so the raw archive is neither pulled nor pushed.
# mini_run: collect-outside-lock
# mini_run: lane-pool ukoew
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Commons evidence archive backfill}"
export PYTHONUNBUFFERED=1
rc=0
cdx=()
IFS=',' read -ra files <<< "${UK_OEW_CDX:-}"
for f in "${files[@]}"; do [ -n "$f" ] && cdx+=(--cdx-file "$f"); done
redo=()
[ "${UK_OEW_REDO_EMPTY:-}" = 1 ] && redo=(--redo-empty)
python3 tools/uk_oral_evidence_wayback.py "${cdx[@]}" "${redo[@]}" --budget-seconds "${UK_OEW_SECONDS:-18000}" --gaps-ok || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
