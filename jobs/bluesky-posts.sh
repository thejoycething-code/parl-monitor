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
# Up to 200 a week, two sessions at once (22 November 2026, Chris: "Do 2"):
# the X and Facebook backlog adds about 25 posts on our ground a week to
# Bluesky's, and two workers keep it inside the job's hour.
JUDGE_WORKERS="${JUDGE_WORKERS:-2}" bash tools/session_judge.sh tools/bluesky_posts.py "${BLUESKY_READ_MAX:-200}" 25
jrc=$?
[ "$jrc" -eq 0 ] || [ "$jrc" -eq 3 ] || rc=1      # 3 = a gap (no claude): posts wait unread
# A second reading of each said-versus-voted record shown on a profile
# (tools/on_record_check.py; 22 November 2026, Chris: "Do 3"): NO drops a
# record a misreading made, YES marks it checked. Same free session judge.
SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import on_record_check as c; print(c.CHECK_PROMPT)')" \
  bash tools/session_judge.sh tools/on_record_check.py "${ON_RECORD_CHECK_MAX:-100}" 25
crc=$?
[ "$crc" -eq 0 ] || [ "$crc" -eq 3 ] || rc=1
# Drafted asks to the top persuadable members on each live bill
# (tools/target_asks.py; 22 November 2026, Chris: "build 2"). Drafts only,
# for Chris to approve; Sonnet, since each is a short letter, not a score.
SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import target_asks as c; print(c.ASK_PROMPT)')" \
  CLAUDE_MODEL="${ASK_MODEL:-sonnet}" JUDGE_WORKERS="${ASK_WORKERS:-2}" \
  bash tools/session_judge.sh tools/target_asks.py "${TARGET_ASK_MAX:-20}" 5
arc=$?
[ "$arc" -eq 0 ] || [ "$arc" -eq 3 ] || rc=1
# Drafted responses to open consultations and calls for evidence on our issues
# (tools/response_drafts.py; 22 November 2026, Chris: "Definitely build 2").
# Soonest deadline first, a few a week; Chris gets a DM listing the new ones.
SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import response_drafts as c; print(c.RESPONSE_PROMPT)')" \
  CLAUDE_MODEL="${RESPONSE_MODEL:-sonnet}" JUDGE_WORKERS=1 \
  bash tools/session_judge.sh tools/response_drafts.py "${RESPONSE_DRAFT_MAX:-3}" 1
drc=$?
[ "$drc" -eq 0 ] || [ "$drc" -eq 3 ] || rc=1
python3 tools/response_drafts.py --notify || echo "  [gap] response drafts: the DM step failed"
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
