#!/bin/bash
# Ireland's employment and equality decisions back to 1996 (23 December 2026):
# tools/ie_wrc.py --since IE_WRC_SINCE, every lane walked newest first to its
# end, 3 s a request (about 3,000 decisions, two to three hours). Re-running is
# safe: decisions held are not read again.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ie-wrc-backfill >> ~/runner/logs/ie-wrc-backfill.log 2>&1 &
#
#     IE_WRC_SINCE   first date (default 1996-01-01)
#     IE_WRC_BUDGET  seconds (default 14400)
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-IE employment decisions backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
python3 tools/ie_wrc.py --since "${IE_WRC_SINCE:-1996-01-01}" --budget-seconds "${IE_WRC_BUDGET:-14400}"
rc=$?
[ "$rc" = 0 ] || [ "$rc" = 3 ] || exit "$rc"
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
