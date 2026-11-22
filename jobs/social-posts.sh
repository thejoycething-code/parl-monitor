#!/bin/bash
# Members' X and Facebook posts on the Mac Mini (tools/mini_run.sh
# social-posts; tools/social_posts.py; 22 November 2026, Chris: "build the
# Facebook and X post-ID finder and fetchers ... all posts even if just one
# at a time", "Free, partial", "Approve both oEmbeds"). Tuesdays 15:20
# London: find post links (the Wayback Machine's index, members' own
# websites), then read the oldest unread ones, one at a time, up to the caps
# (X by X's oEmbed, Facebook from its Wayback capture); keep those on our
# ground in member_posts. Wednesday's jobs/bluesky-posts.sh has the free
# session judge read them with the Bluesky ones. No key, no spend.
#
# THE BACKLOG: SOCIAL_BACKFILL=true also finds links back to 4 July 2024
# (once, by hand; the reads then drain over the following weeks):
#   cd ~ && SOCIAL_BACKFILL=true JOB_TIMEOUT=14400 nohup \
#     ~/runner/parl-monitor/tools/mini_run.sh social-posts >> ~/runner/logs/social-posts.log 2>&1 &
# SOCIAL_READ=N caps this run's reads per platform (0: find only).
#
# MINI ONLY, NO GITHUB WORKFLOW (tools/coverage.py ON_DEMAND): a missed week
# is caught up by the next, since the find looks back three weeks.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Social posts}"
export PYTHONUNBUFFERED=1
on() { [ "${1:-}" = "true" ] || [ "${1:-}" = "1" ]; }
args=()
on "${SOCIAL_BACKFILL:-}" && args+=(--backfill)
[ -n "${SOCIAL_READ:-}" ] && args+=(--read "$SOCIAL_READ")
rc=0
python3 tools/social_posts.py "${args[@]}" || rc=1
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
python3 tools/db_state.py --push || rc=1
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
exit $rc
