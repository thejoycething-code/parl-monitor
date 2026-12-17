#!/bin/bash
# UN General Assembly and Security Council votes, 2010 to now, state by
# state, from the UN Digital Library's voting data (17 December 2026, thread
# "Close EU and UN data gaps"): un_votes held one Human Rights Council
# session and nothing from New York. A year at a time, some 400 records a
# year at 100 a page, 2 s apart: a few minutes in all. Re-running is safe
# (upserts by the Library's record id).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     un-dl-votes-backfill >> ~/runner/logs/un-dl-votes-backfill.log 2>&1 &
#
#     UN_DL_SINCE   first year (default 2010)
#     UN_DL_UNTIL   last year (default this year)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool undl
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UN votes backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/un_dl_votes.py --since "${UN_DL_SINCE:-2010}" \
  --until "${UN_DL_UNTIL:-$(date +%Y)}"
case $? in
  0) ;;
  3) echo "  [gap] un-dl-votes recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
