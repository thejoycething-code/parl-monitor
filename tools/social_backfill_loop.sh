#!/bin/bash
# Run jobs/social-backfill.sh batch after batch until the backlog is done
# (22 November 2026, Chris: "Save along the way and in batches of 100-200").
# Each pass is one tools/mini_run.sh social-backfill: a batch of accounts and
# reads, saved and published before the next starts. After each pass it asks
# the published store (read-only, tools/social_posts.py --left) what is left:
# accounts not yet backfilled, and links unread. It stops when both are 0,
# after SOCIAL_LOOP_MAX passes (default 1000), or after two failed passes in a
# row (a failure DM has gone out). The weekly jobs/social-posts.sh keeps
# reading meanwhile; the lock keeps them apart.
#   cd ~ && nohup ~/runner/parl-monitor/tools/social_backfill_loop.sh >> ~/runner/logs/social-backfill.log 2>&1 &
# SOCIAL_LOOP_READS=0: stop once every account is backfilled (leave the reads
# to the weekly).
set -u
RUNNER="${RUNNER:-$HOME/runner}"
CLONE="$RUNNER/parl-monitor"
max="${SOCIAL_LOOP_MAX:-1000}"
fails=0
# A reading pass that reads nothing (X refusing our first requests) waits
# before the next (28 November 2026, Chris: "yes, fix it": 50 passes in a row
# asked X every 8 minutes for 8 hours and read 3 links each). The wait starts
# at SOCIAL_IDLE_WAIT seconds (default 1800) and doubles to at most
# SOCIAL_IDLE_WAIT_MAX (default 14400); a pass that reads resets it.
idle_wait="${SOCIAL_IDLE_WAIT:-1800}"
idle_max="${SOCIAL_IDLE_WAIT_MAX:-14400}"
wait_s="$idle_wait"
idle=0
idle_stop="${SOCIAL_IDLE_STOP:-6}"
for ((pass = 1; pass <= max; pass++)); do
  # Two kinds of pass (22 November 2026, Chris: "Make all three changes"):
  # while accounts are left, a finding pass of SOCIAL_BATCH accounts with
  # 375 X and 25 Facebook reads; once every account is found, reading passes of
  # SOCIAL_READ_BIG X (3,450) and SOCIAL_READ_BIG_FB Facebook (50) links,
  # about an hour each, every one saved.
  # Reading time moved to X (22 November 2026, Chris: "shift it to X"): the
  # first batch's 200 Facebook reads gave 188 with no text and none of ours,
  # so Facebook keeps a trickle (25 a finding pass, 50 a reading pass) to
  # notice if it starts answering, and X takes the rest of the time.
  read -r accts unread < <(cd "$CLONE" && python3 tools/social_posts.py --left 2>/dev/null) || true
  if [ "${accts:-1}" = 0 ]; then
    # Reading passes of 3,450 X links (28 November 2026, Chris: "lower the
    # cap back to 3,450"). The 10,000 tried that day, with 4 reads in flight
    # and up to 10 three-minute waits when X refused, read slower (0.37 and
    # 0.04 links/s against about 0.58): X went on refusing after each wait.
    # So one read at a time and no waits; a pass ends on X's third refusal
    # in a row, and at about 1.4 links/s 3,450 stays well inside JOB_TIMEOUT.
    # SOCIAL_WORKERS and SOCIAL_PAUSES still override (tools/social_posts.py).
    export SOCIAL_READ="${SOCIAL_READ_BIG:-3450}" SOCIAL_READ_FB="${SOCIAL_READ_BIG_FB:-50}" JOB_TIMEOUT=7200 \
      SOCIAL_WORKERS="${SOCIAL_WORKERS:-1}" SOCIAL_PAUSES="${SOCIAL_PAUSES:-0}"
    kind="reading"
  else
    export SOCIAL_READ="${SOCIAL_FIND_READ:-375}" SOCIAL_READ_FB="${SOCIAL_FIND_READ_FB:-25}" JOB_TIMEOUT=7200
    kind="finding"
  fi
  unread_before="${unread:-}"
  echo "$(date -u +%FT%TZ) social backfill: pass $pass ($kind; ${accts:-?} account(s) to find, ${unread:-?} link(s) unread)"
  if bash "$CLONE/tools/mini_run.sh" social-backfill; then fails=0; else fails=$((fails + 1)); fi
  [ "$fails" -ge 2 ] && { echo "social backfill: two failed passes in a row; stopping"; exit 1; }
  read -r accts unread < <(cd "$CLONE" && python3 tools/social_posts.py --left 2>/dev/null) || true
  echo "social backfill: ${accts:-?} account(s) still to backfill, ${unread:-?} link(s) unread"
  # "Nothing read" is the backlog not shrinking, not staying equal: the weekly
  # adds new links meanwhile (28 Nov to 4 Dec 2026 the backlog grew 3,343 ->
  # 3,493 while every pass hit X's 403 and the loop never backed off).
  if [ "$kind" = reading ] && [[ "$unread_before" =~ ^[0-9]+$ ]] && [[ "${unread:-}" =~ ^[0-9]+$ ]] \
      && [ "$unread" -ge "$unread_before" ] && [ "$unread" != 0 ]; then
    idle=$((idle + 1))
    # Stop after SOCIAL_IDLE_STOP idle passes in a row (default 6, about a day
    # at the longest wait): X is refusing the Mini; the weekly keeps reading.
    [ "$idle" -ge "$idle_stop" ] && {
      echo "social backfill: $idle passes in a row read nothing (X refusing); stopping. The weekly keeps reading."
      exit 0; }
    echo "social backfill: nothing read this pass; waiting ${wait_s}s before the next"
    sleep "$wait_s"
    wait_s=$((wait_s * 2)); [ "$wait_s" -gt "$idle_max" ] && wait_s="$idle_max"
  else
    idle=0
    wait_s="$idle_wait"
  fi
  [ "${accts:-1}" = 0 ] && { [ "${SOCIAL_LOOP_READS:-1}" = 0 ] || [ "${unread:-1}" = 0 ]; } && {
    echo "social backfill: done"; exit 0; }
done
echo "social backfill: stopped after $max passes"
