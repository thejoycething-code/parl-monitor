#!/bin/bash
# Guatemala history, the Mac Mini's half: the CLOCK, not the work.
#
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
# mini_run: collect-outside-lock
#
# Run by hand: tools/mini_run.sh gt-history-backfill (15 November 2026: Chris,
# "Find alternative ways around the remaining gaps"). congreso.gob.gt answers
# the Mini with an Incapsula challenge, never worked around, so this asks for
# .github/workflows/gt-history.yml, which runs jobs/gt-history-collect.sh on
# GitHub's runner. Each run costs up to about an hour of Actions minutes:
# run it only when Chris asks.
#
#     JOB_TIMEOUT=6000 tools/mini_run.sh gt-history-backfill
#
#     GT_HISTORY_SECONDS  the GitHub run's clock (default 2700)
#     GT_HISTORY_SINCE    the first session date (default 2010-01-01)
set -eo pipefail
cd "$(dirname "$0")/.."
# Save-only locking, as jobs/mx-history-backfill.sh (tools/github_half.sh).
source tools/github_half.sh
rc=0
github_half gt-history.yml -f seconds="${GT_HISTORY_SECONDS:-2700}" \
  -f since="${GT_HISTORY_SINCE:-2010-01-01}" || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "gt-history: GitHub's run did not collect (tools/github_half.sh exit $rc)" >&2
  exit 1
fi
echo "gt-history: GitHub's run collected"
