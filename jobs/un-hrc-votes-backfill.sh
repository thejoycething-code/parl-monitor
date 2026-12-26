#!/bin/bash
# UN Human Rights Council recorded votes, session by session, from each
# session's report A/HRC/<n>/2 (17 December 2026, thread "Close EU and UN data
# gaps"): un_votes held session 58 only. Reports to about 2015 print a
# different vote layout, read since the same day (src/ingest/un_votes.py).
# One 200-page PDF a session, 2 s apart; sessions 13 to 15 (2010) have reports
# under their own symbols (un_votes.EARLY_REPORTS). Re-running is safe (upserts).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     un-hrc-votes-backfill >> ~/runner/logs/un-hrc-votes-backfill.log 2>&1 &
#
#     UN_HRC_FIRST  first session (default 13, March 2010; 13-15 have their own report symbols)
#     UN_HRC_LAST   last session (default 63; 60-63 from the General Assembly records)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool undl
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UN HRC votes backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
read_any=0
for s in $(seq "${UN_HRC_LAST:-63}" -1 "${UN_HRC_FIRST:-13}"); do
  if python3 tools/un_votes.py "$s" | grep -E "recorded vote\(s\) in|could not|no recorded votes|joined"; then
    read_any=1
  fi
done
[ "$read_any" -eq 1 ] || rc=1
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
