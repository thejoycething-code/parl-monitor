#!/bin/bash
# Ireland's members for one House, read on demand (24 December 2026): one
# tools/ie_rollcalls.py members-only read (no bills, no divisions) for the Dail
# and Seanad named, whose fill_parties step gives every stored vote with no
# party the party a member's spell now covers. Added for the 31st Dail's
# by-election winners (PRs 2282 and 2284): about 1,680 stored votes had no
# party. Re-running is safe: members upsert, and no row is deleted.
#
#   cd ~ && IE_DAIL=31 IE_SEANAD=24 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ie-members-backfill >> ~/runner/logs/ie-members-backfill.log 2>&1 &
#
#     IE_DAIL    the Dail (default the reader's current one)
#     IE_SEANAD  the Seanad (default the reader's current one)
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-IE members backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
ARGS=(--no-bills --no-divisions)
[ -n "${IE_DAIL:-}" ] && ARGS+=(--dail "$IE_DAIL")
[ -n "${IE_SEANAD:-}" ] && ARGS+=(--seanad "$IE_SEANAD")
python3 tools/ie_rollcalls.py "${ARGS[@]}"
rc=$?
[ "$rc" = 0 ] || [ "$rc" = 3 ] || exit "$rc"
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
