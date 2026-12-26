#!/bin/bash
# EU plenary speeches' words, 2010 to June 2021, on our ground (18
# December 2026, thread "Close EU and UN data gaps"): eu_speeches starts in
# July 2021 and doceo bot-checks programs, so each sitting day's verbatim
# report is read from the Internet Archive and tied to the MEP by
# eu_debate_turns' anchor. About 450 days, one page each. Re-running is safe.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     eu-cre-wayback-backfill >> ~/runner/logs/eu-cre-wayback-backfill.log 2>&1 &
#
# EU_CRE_FROM_REPORT=1 (26 December 2026): list the turns from the reports
# themselves, not Parltrack (thin for 2018), for the 8th term:
#   cd ~ && EU_CRE_FROM_REPORT=1 EU_CRE_SINCE=2018-01-01 EU_CRE_UNTIL=2019-01-01 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh eu-cre-wayback-backfill \
#     >> ~/runner/logs/eu-cre-wayback-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool euparltrack
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU verbatim Wayback backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/eu_cre_wayback.py ${EU_CRE_FROM_REPORT:+--from-report} \
  --since "${EU_CRE_SINCE:-2010-01-01}" --until "${EU_CRE_UNTIL:-2021-07-01}"
case $? in
  0) ;;
  3) echo "  [gap] eu-cre-wayback recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
