#!/bin/bash
# Issue-by-issue speech scores loaded into stance_area ONCE, on the Mac Mini,
# BY HAND (22 December 2026; Chris chose "Both: fix and new scores" on the
# decision card): tools/import_area_scores.py with the profiles review files in
# data/profiles-review-2026-12-22/. Idempotent: run again, it writes the same rows.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh area-scores-import \
#     >> ~/runner/logs/area-scores-import.log 2>&1 &
#
# No network and no raw files, so it runs under the writers' lock, not in a lane.
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Area scores import}"
export PYTHONUNBUFFERED=1
python3 tools/import_area_scores.py || exit $?
python3 tools/db_state.py --push
