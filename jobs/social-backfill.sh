#!/bin/bash
# Members' X and Facebook posts, the BACKLOG, in batches that each save
# (tools/mini_run.sh social-backfill; tools/social_posts.py; 22 November
# 2026, Chris: "Save along the way and in batches of 100-200"). One run reads
# the archive index of the next SOCIAL_BATCH accounts (default 150) back to
# 4 July 2024 and reads up to SOCIAL_READ unread X links (default 200) and
# SOCIAL_READ_FB Facebook ones (default the same), newest first, then saves and publishes like any collector, so a run cut short
# loses one batch at most. social_scan is the cursor. Run by hand, again and
# again, by tools/social_backfill_loop.sh until nothing is left:
#   cd ~ && nohup ~/runner/parl-monitor/tools/social_backfill_loop.sh >> ~/runner/logs/social-backfill.log 2>&1 &
# Its own heartbeat (tools/coverage.py ON_DEMAND), never the weekly's.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Social posts backfill}"
export PYTHONUNBUFFERED=1
rc=0
python3 tools/social_posts.py --backfill --batch "${SOCIAL_BATCH:-150}" --read "${SOCIAL_READ:-200}" \
  --read-facebook "${SOCIAL_READ_FB:-${SOCIAL_READ:-200}}" \
  --workers "${SOCIAL_WORKERS:-1}" --pauses "${SOCIAL_PAUSES:-0}" \
  ${SOCIAL_REQUEUE_SINCE:+--requeue-unavailable "$SOCIAL_REQUEUE_SINCE"} || rc=1
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
python3 tools/db_state.py --push || rc=1
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
exit $rc
