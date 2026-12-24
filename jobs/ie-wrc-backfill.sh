#!/bin/bash
# Ireland's employment and equality decisions back to 1996 (23 December 2026):
# tools/ie_wrc.py --since IE_WRC_SINCE, every lane walked newest first to its
# end, 3 s a request (about 3,000 decisions, two to three hours). Re-running is
# safe: decisions held are not read again.
#
#   cd ~ && JOB_TIMEOUT=15000 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ie-wrc-backfill >> ~/runner/logs/ie-wrc-backfill.log 2>&1 &
#
#     IE_WRC_SINCE   first date (default 1996-01-01)
#     IE_WRC_BUDGET  seconds (default 14400)
#     IE_WRC_LANES   comma-separated phrases instead of the tool's LANES (a resume)
#     IE_WRC_MAX_PAGES  a lane's walk back (default 200; "belief" needs more)
#     JOB_TIMEOUT    mini_run's limit: set it above IE_WRC_BUDGET (15000), or
#                    mini_run's default of 3600 s stops the walk after an hour
#                    and nothing is published
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-IE employment decisions backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
ARGS=(--since "${IE_WRC_SINCE:-1996-01-01}" --budget-seconds "${IE_WRC_BUDGET:-14400}")
[ -n "${IE_WRC_LANES:-}" ] && ARGS+=(--lanes "$IE_WRC_LANES")
[ -n "${IE_WRC_MAX_PAGES:-}" ] && ARGS+=(--max-pages "$IE_WRC_MAX_PAGES")
python3 tools/ie_wrc.py "${ARGS[@]}"
rc=$?
python3 tools/ie_wrc.py --regate || rc=1
[ "$rc" = 0 ] || [ "$rc" = 3 ] || exit "$rc"
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
