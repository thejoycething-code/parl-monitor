#!/bin/bash
# The Dominican Senate's electronic vote boards read from every sitting's
# broadcast since April 2022, on the Mac Mini, BY HAND (10 December 2026,
# Chris: "keep going across all threads to solve gaps"; the per-senator vote
# gap of the DSpace actas): tools/do_senate_boards.py. Each sitting day's
# video is downloaded to the SSD (/Volumes/M6 Mini SSD/runner/do-senate-boards-video, video only,
# at most 480p), its boards read and matched to the day's acta votes, the
# read saved to data/do/senate-boards/reads/ and the video deleted. Tiles are
# named from data/do/senate-tile-maps.json; boards are stored only for the
# clean days of a verified map. Exit 3 means days remain or gaps, and what was
# read is saved. Run it again until it says 0 left.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     do-senate-boards >> ~/runner/logs/do-senate-boards.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Dominican Senate vote boards backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/do_senate_boards.py --budget-seconds 12600 || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] do-senate-boards: days remain or gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
