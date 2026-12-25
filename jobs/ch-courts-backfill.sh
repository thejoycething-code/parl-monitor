#!/bin/bash
# Swiss Federal Supreme Court daily lists, back-walk (15 December 2026, thread
# "Close and merge more data gaps"): ch_rulings held 3 decisions from 26 May
# 2025 (where the BGE backfill stops) to March 2026, because the weekly reads
# only its window. search.bger.ch refuses the Mini (Imperva), so this asks
# GitHub's ch-weekly.yml for its court half with a date range; in a collect
# lane GitHub stages (stage_only) and the save merges it under the lock.
#
#   cd ~ && JOB_TIMEOUT=6000 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ch-courts-backfill >> ~/runner/logs/ch-courts-backfill.log 2>&1 &
#
#     CH_COURTS_SINCE  first day (default 2025-05-26)
#     CH_COURTS_UNTIL  last day (default 2026-06-15)
#
# GitHub's clock is 2,700 s (about 275 weekday lists at the 2 s crawl delay);
# a run that stops early records a gap, and a re-run with an earlier
# CH_COURTS_UNTIL continues (held decisions are upserted, never duplicated).
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
# mini_run: collect-outside-lock
# mini_run: lane-pool courts
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Swiss court lists backfill}"
source tools/github_half.sh
rc=0
github_half ch-weekly.yml -f courts_github=true \
  -f courts_since="${CH_COURTS_SINCE:-2025-05-26}" \
  -f courts_until="${CH_COURTS_UNTIL:-2026-06-15}" || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "ch-courts-backfill: GitHub's run did not collect (tools/github_half.sh exit $rc)" >&2
  exit 1
fi
echo "ch-courts-backfill: GitHub's run collected"
