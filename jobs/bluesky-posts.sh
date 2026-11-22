#!/bin/bash
# Members' Bluesky posts on the Mac Mini (tools/mini_run.sh bluesky-posts;
# tools/bluesky_posts.py; 22 November 2026, Chris: "Do A and B", "Is there a
# free way of doing C?"). Wednesdays 10:40 London: read the last 30 days of
# every member's own Bluesky posts (handles from Parliament's Members API),
# keep those on our ground, have the free session judge read each onto the
# stance scale, then publish the store. src/on_record.py pairs them with the
# member's votes at the next deploy. No key, no spend, nothing from GitHub.
# The judge reads every unread post in member_posts, so the X and Facebook
# posts Tuesday's jobs/social-posts.sh kept are read here too.
#
# MINI ONLY, NO GITHUB WORKFLOW: a missed week is caught up by the next, since
# the look back (30 days) is longer than the gap.
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Bluesky posts}"
export PYTHONUNBUFFERED=1
rc=0
python3 tools/bluesky_posts.py --days "${BLUESKY_DAYS:-30}" || rc=1
bash tools/session_judge.sh tools/bluesky_posts.py "${BLUESKY_READ_MAX:-100}" 25
jrc=$?
[ "$jrc" -eq 0 ] || [ "$jrc" -eq 3 ] || rc=1      # 3 = a gap (no claude): posts wait unread
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
