#!/bin/bash
# One Camera deputy, one person (13 December 2026; tools/it_people.py): read
# the Openpolis person behind every 18th and 19th legislature membership, then
# join each deputy's keys (src/it_people.py). On the Mac Mini, BY HAND:
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     it-people-backfill >> ~/runner/logs/it-people-backfill.log 2>&1 &
#
# A few dozen requests; a run resumes (a member with a person is not asked
# for again). The weekly and the sitting-records backfill link after every
# load, so this is needed once.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c).
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Italy deputy persons backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/it_people.py --openpolis || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] it-people: some members have no Openpolis person yet; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
