#!/bin/bash
# The Italian Senate's bills, votes and positions of 2008 to 2018 from its own
# open data files on GitHub, on the Mac Mini, BY HAND (13 December 2026, gap
# filling; tools/it_senato_dump.py). A run reads a legislature whole, in
# minutes, and can be repeated: every row is keyed.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     it-senato-dump-backfill >> ~/runner/logs/it-senato-dump-backfill.log 2>&1 &
#
#     LEGS      legislatures, in order (default "17 16")
#
# Then run it-stenografici-backfill: the Senate's bills put more of the
# Camera's votes on our ground, and those owe positions.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c).
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Italy Senate open data backfill}"
export PYTHONUNBUFFERED=1
LEGS="${LEGS:-17 16}"
python3 tools/raw_state.py --pull || exit 1
rc=0
for leg in $LEGS; do
  python3 tools/it_senato_dump.py --legislature "$leg" || rc=1
done
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
