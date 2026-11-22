#!/bin/bash
# Run jobs/social-backfill.sh batch after batch until the backlog is done
# (22 November 2026, Chris: "Save along the way and in batches of 100-200").
# Each pass is one tools/mini_run.sh social-backfill: a batch of accounts and
# reads, saved and published before the next starts. After each pass it asks
# the published store (read-only, tools/social_posts.py --left) what is left:
# accounts not yet backfilled, and links unread. It stops when both are 0,
# after SOCIAL_LOOP_MAX passes (default 400), or after two failed passes in a
# row (a failure DM has gone out). The weekly jobs/social-posts.sh keeps
# reading meanwhile; the lock keeps them apart.
#   cd ~ && nohup ~/runner/parl-monitor/tools/social_backfill_loop.sh >> ~/runner/logs/social-backfill.log 2>&1 &
# SOCIAL_LOOP_READS=0: stop once every account is backfilled (leave the reads
# to the weekly).
set -u
RUNNER="${RUNNER:-$HOME/runner}"
CLONE="$RUNNER/parl-monitor"
max="${SOCIAL_LOOP_MAX:-400}"
fails=0
for ((pass = 1; pass <= max; pass++)); do
  echo "$(date -u +%FT%TZ) social backfill: pass $pass"
  if bash "$CLONE/tools/mini_run.sh" social-backfill; then fails=0; else fails=$((fails + 1)); fi
  [ "$fails" -ge 2 ] && { echo "social backfill: two failed passes in a row; stopping"; exit 1; }
  read -r accts unread < <(cd "$CLONE" && python3 tools/social_posts.py --left 2>/dev/null) || true
  echo "social backfill: ${accts:-?} account(s) still to backfill, ${unread:-?} link(s) unread"
  [ "${accts:-1}" = 0 ] && { [ "${SOCIAL_LOOP_READS:-1}" = 0 ] || [ "${unread:-1}" = 0 ]; } && {
    echo "social backfill: done"; exit 0; }
done
echo "social backfill: stopped after $max passes"
