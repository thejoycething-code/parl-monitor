#!/bin/bash
# Guatemala history, the work: the Congreso's sessions, roll calls and each
# deputy's position back to 2010 (15 November 2026: Chris, "Find alternative
# ways around the remaining gaps"), by tools/gt_rollcalls.py --since. The
# collector resumes from the store (a vote page already read is never asked
# again), so each run carries on where the last one stopped.
#
# Called by .github/workflows/gt-history.yml only: congreso.gob.gt answers
# the Mac Mini with an Incapsula challenge (never worked around) and GitHub's
# runners with the pages, so the Mini's nightly history drain cannot read
# Guatemala. The Mini dispatches the workflow (jobs/gt-history-backfill.sh).
#
#     GT_HISTORY_SECONDS  the run's clock (default 2700)
#     GT_HISTORY_SINCE    the first session date (default 2010-01-01)
#
# Exit 0 when it stored what it could (gaps are [gap] lines and rows in the
# gaps table); 1 when the host challenged GitHub too (nothing published).
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Guatemala history}"
rc=0
# Members are the current roster only (the weekly reads it).
python3 tools/gt_rollcalls.py --since "${GT_HISTORY_SINCE:-2010-01-01}" --no-members \
  --budget-seconds "${GT_HISTORY_SECONDS:-2700}" || rc=$?
if [ "$rc" -eq 3 ]; then
  echo "  [gap] gt-history: gaps recorded; kept what it stored"
  exit 0
fi
[ "$rc" -eq 0 ] && echo "gt-history: the run's window is read"
exit "$rc"
