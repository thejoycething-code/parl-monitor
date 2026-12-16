#!/bin/bash
# European Court of Human Rights judgments 2010 to now on the court watch's
# search terms, from HUDOC's RSS search feed (16 December 2026, thread "Close
# and merge more data gaps"): eu_judgments held nothing before April 2026.
# About 190 feed pages, one every 3 s (10 minutes); judgments on our ground
# only. Re-running is safe (held judgments are skipped).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     eu-hudoc-backfill >> ~/runner/logs/eu-hudoc-backfill.log 2>&1 &
#
#     EU_HUDOC_SINCE  first year (default 2010)
#     EU_HUDOC_UNTIL  last year (default 2026)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool eucjeu
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU HUDOC backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/eu_hudoc_backfill.py --since "${EU_HUDOC_SINCE:-2010}" \
  --until "${EU_HUDOC_UNTIL:-2026}"
case $? in
  0) ;;
  3) echo "  [gap] eu-hudoc recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
