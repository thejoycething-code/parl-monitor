#!/bin/bash
# Slovakia: the 9th term's plenary speeches from Parlament SR's export endpoint,
# BY HAND on the Mac Mini (17 November 2026). Not a feed and not scheduled (no
# plist, no workflow): the one-off export its founder suggested, before the
# weekly's updated_since syncs (tools/sk_parlamentsr_export.py has the why).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh sk-export-backfill \
#     >> ~/runner/logs/sk-export-backfill.log 2>&1 &
#
#     SK_EXPORT_FROM / SK_EXPORT_TO   the period (default 2023-10-25 .. today);
#                                     a run the budget stopped names the day to
#                                     resume from in its gap line
#     SK_EXPORT_BUDGET                seconds (default 10800)
#     SK_EXPORT_DRY=1                 count only, store nothing, publish nothing
set -eo pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Slovakia export backfill}"
export PYTHONUNBUFFERED=1
# The key is in ~/runner/env (SK_PARLAMENTSR_KEY), exported for this step only, never echoed.
if [ -z "${SK_PARLAMENTSR_KEY:-}" ] && [ -r "$HOME/runner/env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$HOME/runner/env"
  set +a
fi
rc=0
python3 tools/sk_parlamentsr_export.py --from "${SK_EXPORT_FROM:-2023-10-25}" \
  ${SK_EXPORT_TO:+--to "$SK_EXPORT_TO"} --budget-seconds "${SK_EXPORT_BUDGET:-10800}" \
  ${SK_EXPORT_DRY:+--dry-run} || rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "sk-parlamentsr-export failed (exit $rc); nothing published"
  exit "$rc"
fi
[ -z "${SK_EXPORT_DRY:-}" ] || exit 0
# The archive before the store; both merge, never clobber.
rc=0
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
