#!/bin/bash
# EU roll calls 2010 to June 2019 (7th and 8th terms), every MEP's vote, from
# Parltrack's open data dumps (17 December 2026, thread "Close EU and UN data
# gaps"): eu_divisions held nothing before July 2019 (tools/eu_rcv.py reads
# the 9th term on). Three dumps, about 75 MB compressed, read once; the votes
# JSON is about 650 MB in memory. Only roll calls on our ground are stored.
# Re-running is safe (upserts).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     eu-parltrack-backfill >> ~/runner/logs/eu-parltrack-backfill.log 2>&1 &
#
#     EU_PT_SINCE   from this date (default 2010-01-01)
#     EU_PT_UNTIL   before this date (default 2019-07-02)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool euparltrack
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU Parltrack backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/eu_parltrack_votes.py --since "${EU_PT_SINCE:-2010-01-01}" \
  --until "${EU_PT_UNTIL:-2019-07-02}"
case $? in
  0) ;;
  3) echo "  [gap] eu-parltrack recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
