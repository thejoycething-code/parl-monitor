#!/bin/bash
# Mexico history, the Mac Mini's half: the CLOCK, not the work.
#
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
# mini_run: collect-outside-lock
#
# Run by hand: tools/mini_run.sh mx-history-backfill (13 November 2026: Chris, "Let's
# do an extra two history runs"). The Chamber of Deputies' hosts refuse UK
# addresses, so this asks for .github/workflows/mx-history.yml, which runs
# jobs/mx-history-collect.sh on GitHub's runner (save-only locking below).
# Each run costs up to about an hour of Actions minutes: run it only when
# Chris asks.
#
# Start it (the collect phase waits about 60 minutes for GitHub):
#     JOB_TIMEOUT=6000 tools/mini_run.sh mx-history-backfill
#
#     MX_HISTORY_SECONDS  the GitHub run's clock (default 2700)
#     MX_HISTORY_LEGS     legislatures, in order (default "65 64")
#     MX_HISTORY_SHARD    K/N: this run's share of the votes (default all)
#     MX_HISTORY_WHAT     votes (default), proposiciones (the Gaceta's older
#                         day issues back to 2018, 10 December 2026) or speeches: the Crónica's unread
#                         sittings back to 2018 (7 December 2026: Chris,
#                         "build an mx-chamber speeches backfill on the Mini")
#
# SPEECHES, four side by side (about 830 sittings; each shard ~15 minutes):
#     for k in 0 1 2 3; do MX_HISTORY_WHAT=speeches MX_HISTORY_SHARD=$k/4 \
#       MINI_BACKFILL_LANES=4 JOB_TIMEOUT=6000 nohup tools/mini_run.sh mx-history-backfill \
#       > ~/runner/logs/mx-speeches-shard-$k.log 2>&1 & sleep 180; done
#
# SIDE BY SIDE (15 November 2026: Chris, "Can we run these side by side"):
# N runs, each with MX_HISTORY_SHARD=K/N, MINI_BACKFILL_LANES>=N, started a
# few minutes apart (github_half finds its run by start time):
#     for k in 0 1 2; do MX_HISTORY_SHARD=$k/3 MINI_BACKFILL_LANES=3 \
#       JOB_TIMEOUT=6000 nohup tools/mini_run.sh mx-history-backfill \
#       > ~/runner/logs/mx-history-shard-$k.log 2>&1 & sleep 180; done
# Each collects in its own lane (GitHub's stage_only runs are in groups of
# their own) and saves under the lock in turn.
set -eo pipefail
cd "$(dirname "$0")/.."
# SAVE-ONLY LOCKING (15 November 2026: Chris, "Switch both to save-only
# locking"): tools/github_half.sh, as jobs/mx-weekly.sh. In a backfill lane
# GitHub stages its change (stage_only) and the save merges it under the
# writers' lock; run the old way (MINI_COLLECT=0), GitHub publishes while
# the Mini holds its lock.
source tools/github_half.sh
rc=0
github_half mx-history.yml -f seconds="${MX_HISTORY_SECONDS:-2700}" \
  -f legislatures="${MX_HISTORY_LEGS:-65 64}" -f shard="${MX_HISTORY_SHARD:-}" \
  -f what="${MX_HISTORY_WHAT:-votes}" || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "mx-history: GitHub's run did not collect (tools/github_half.sh exit $rc)" >&2
  exit 1
fi
echo "mx-history: GitHub's run collected"
