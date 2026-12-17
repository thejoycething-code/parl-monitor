#!/bin/bash
# WHO SPOKE in EU plenary debates on our ground, 2010 to June 2021, from
# Parltrack's MEP activities dump (17 December 2026, thread "Close EU and UN data
# gaps"): eu_speeches starts in July 2021. Participation only, no words, into
# eu_debate_turns. One dump, 50 MB compressed, read once.
# Re-running is safe (upserts).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     eu-parltrack-speeches-backfill >> ~/runner/logs/eu-parltrack-speeches-backfill.log 2>&1 &
#
#     EU_PTS_SINCE   from this date (default 2010-01-01)
#     EU_PTS_UNTIL   before this date (default 2021-07-01)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool euparltrack
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU Parltrack speeches backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/eu_parltrack_speeches.py --since "${EU_PTS_SINCE:-2010-01-01}" \
  --until "${EU_PTS_UNTIL:-2021-07-01}"
case $? in
  0) ;;
  3) echo "  [gap] eu-parltrack-speeches recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
