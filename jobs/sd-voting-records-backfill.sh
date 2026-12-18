#!/bin/bash
# Senedd named votes of 2014-16 (18 December 2026, thread "Fill all remaining
# UK gaps"), BY HAND on the Mac Mini: archived copies of business.senedd.wales
# "Voting Record dd-mm-yyyy.pdf" (Chris's go, 18 Dec: "Yes I want these used"),
# read by tools/sd_voting_records.py. The live host is never fetched.
#
#   cd ~ && SD_VR_CDX=a.txt,b.txt nohup ~/runner/parl-monitor/tools/mini_run.sh sd-voting-records-backfill \
#     >> ~/runner/logs/sd-voting-records-backfill.log 2>&1 &
#
#     SD_VR_CDX     comma list of saved Wayback listings of business.senedd.wales/documents/ (required)
#     SD_VR_CACHE   folder that keeps each PDF (default ~/runner/sd-voting-records)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish. Every
# fetch is archive=False, so the raw archive is neither pulled nor pushed.
# mini_run: collect-outside-lock
# mini_run: lane-pool sdvotes
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Senedd voting records backfill}"
export PYTHONUNBUFFERED=1
rc=0
cdx=()
IFS=',' read -ra files <<< "${SD_VR_CDX:-}"
for f in "${files[@]}"; do [ -n "$f" ] && cdx+=(--cdx-file "$f"); done
python3 tools/sd_voting_records.py "${cdx[@]}" --cache-dir "${SD_VR_CACHE:-$HOME/runner/sd-voting-records}"
case $? in
  0) ;;
  3) echo "  [gap] sd-voting-records recorded gaps; publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/db_state.py --push || rc=1
exit $rc
