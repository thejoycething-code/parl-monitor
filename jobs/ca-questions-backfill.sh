#!/bin/bash
# Canada: earlier Parliaments' written questions and answers from
# openparliament.ca's API, BY HAND on the Mac Mini, repeatedly until done
# (22 October 2026: Chris, backfill written questions and answers from
# earlier Parliaments). Not a feed and not scheduled (no plist, no workflow).
#
#   cd ~ && JOB_TIMEOUT=19800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ca-questions-backfill >> ~/runner/logs/ca-questions-backfill.log 2>&1 &
#
#     CA_QB_SINCE=YYYY-MM-DD   sittings from this date (default 2010-01-01, where
#                              our stored House Hansard starts)
#     CA_QB_SESSIONS="45-1"  only these sessions (default: 44-1 back to 40-3)
#     CA_QB_REFRESH=1         read again sittings marked done before today
#     CA_QB_MINUTES=N          the clock, checked between sittings (default 300);
#                              keep JOB_TIMEOUT above it with room to publish
#
# tools/ca_openparliament.py --backfill-questions walks the sessions 44-1 back
# to 40-3, newest first, and for each sitting not yet done reads its
# statements (/speeches/?document=, 500 a page) only as far as the written
# questions, storing those on our ground in ca_questions (source
# openparliament) and pq_answers (reader_version openparliament-1); a row the
# House's own pages stored keeps the House's answer. Each finished sitting is
# a row of ca_openparl_qbackfill, so the next run carries on where this one
# stopped. One request at a time, a second apart, the shared HttpClient and
# its User-Agent, version=v1; never the House's hosts, never /search, never
# the main openparliament.ca host. Exit 3: stored what it could, with gaps.
# Then the raw archive and the store are published, as every collector's job.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Canada questions backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
python3 tools/ca_openparliament.py --backfill-questions --since "${CA_QB_SINCE:-2010-01-01}" \
  ${CA_QB_SESSIONS:+--backfill-sessions $CA_QB_SESSIONS} \
  ${CA_QB_REFRESH:+--refresh} \
  --minutes "${CA_QB_MINUTES:-300}" || rc=$?

# The archive before the store; both merge, never clobber. A failed publish
# is a failure whatever the backfill said.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
