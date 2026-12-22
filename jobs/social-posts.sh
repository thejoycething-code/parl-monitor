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
# THE BACKLOG back to 4 July 2024 is jobs/social-backfill.sh, in batches
# that each save (tools/social_backfill_loop.sh). SOCIAL_READ=N caps this
# run's reads per platform (0: find only).
#
# MINI ONLY, NO GITHUB WORKFLOW (tools/coverage.py ON_DEMAND): a missed week
# is caught up by the next, since the find looks back three weeks.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Social posts}"
export PYTHONUNBUFFERED=1
# The reads stop short of mini_run's limit, leaving time for the ads and
# opposition steps and the stage (src/drain.py; 22 December 2026: the weekly
# was killed mid-read on 15 and 22 December and alerted, though its reads
# were staged). mini_run sets JOB_DEADLINE only for backfills.
export JOB_DEADLINE="${JOB_DEADLINE:-$(( $(date +%s) + ${JOB_TIMEOUT:-7200} ))}"
export JOB_RESERVE_S="${JOB_RESERVE_S:-1200}"
args=()
[ -n "${SOCIAL_READ:-}" ] && args+=(--read "$SOCIAL_READ")
rc=0
python3 tools/social_posts.py "${args[@]}" || rc=1
# Members' own paid political ads (tools/mp_ads.py; Chris, 22 November 2026,
# "Add in 5"): Meta's Ad Library API, only once meta_ad_library_token is in
# config/secrets.yaml; until then one line says so. Never fails the job.
python3 tools/mp_ads.py || echo "  [gap] mp ads failed; last week's stand"
# The other side's campaigns: their feeds on our issues, and members naming
# them in Parliament, DMed to Chris when new (tools/opposition_watch.py;
# 22 November 2026, Chris: "build 4").
python3 tools/opposition_watch.py || echo "  [gap] opposition watch failed; next week catches up"
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1
python3 tools/db_state.py --push || rc=1
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
exit $rc
