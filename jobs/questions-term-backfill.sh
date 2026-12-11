#!/bin/bash
# The Netherlands' and Poland's written questions and the government's
# answers back to the start of the current term, BY HAND on the Mac Mini,
# repeatedly until the log says nothing is left (23 October 2026: Chris,
# parity for the leaders). Not a feed and not scheduled (no plist, no
# workflow): the weeklies do the same work five minutes at a time, and this
# only gets it done sooner.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     questions-term-backfill >> ~/runner/logs/questions-term-backfill.log 2>&1 &
#
#     QTB_COUNTRIES="nl pl"   the countries (default both)
#     QTB_MINUTES=N           minutes for each country's answers (default 90);
#                             keep JOB_TIMEOUT above the sum with room to publish
#     QTB_ANSWERS_ONLY=1      read no question list, only the answers, for any
#                             country with a reader (tools/pq_answers.py --list).
#                             11 December 2026: the weeklies' five minutes had
#                             left 3,867 of Spain's unread, 471 of the EU's
#
# For each country: tools/<cc>_chamber.py --only questions, with no --since,
# so src/chamber_store's one-off backfill reads back to the term's start
# (QUESTIONS_TERM_FROM: the Tweede Kamer from 12 November 2025, the Sejm's
# 10th term from 13 November 2023) and marks it done when it finished; then
# tools/pq_answers.py --cc <cc> reads the answers newest first for
# QTB_MINUTES (the Kamer's documented OData, the Sejm's API: both in
# src/robots_guard.DOCUMENTED_APIS; the shared client, one request at a
# time). What it leaves, the weekly reads. Exit 3: stored what it could, with
# gaps. Then the raw archive and the store are published, as every
# collector's job. Never beside another job that writes the store.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Questions term backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
minutes="${QTB_MINUTES:-90}"
for cc in ${QTB_COUNTRIES:-nl pl}; do
  r=0
  if [ "${QTB_ANSWERS_ONLY:-0}" != 1 ]; then
    python3 "tools/${cc}_chamber.py" --only questions --budget-seconds 1800 || r=$?
  fi
  [ "$r" -ne 0 ] && rc=3
  r=0
  python3 tools/pq_answers.py --cc "$cc" --budget-seconds "$((minutes * 60))" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=1; elif [ "$r" -eq 3 ] && [ "$rc" -eq 0 ]; then rc=3; fi
done

# The archive before the store; both merge, never clobber. A failed publish
# is a failure whatever the backfill said.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
