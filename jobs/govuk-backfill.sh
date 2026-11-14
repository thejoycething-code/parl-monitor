#!/bin/bash
# GOV.UK publications, BY HAND on the Mac Mini (18 October 2026): the
# collector (tools/govuk_docs.py) over a longer window than the Sunday
# pull's 14 days, so a publication from before every department and the
# text read (PR #233) is on the store: the FCDO's 24 September 2026 CHOICES
# press release first. Not scheduled (no plist, no workflow); the Sunday
# pull carries on from there. Safe to rerun: every write is an upsert, and
# a text already read and unchanged is not read again.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh govuk-backfill \
#     >> ~/runner/logs/govuk-backfill.log 2>&1 &
#
#     GOVUK_SINCE_DAYS   the publications window in days (default 30)
#
# Reads only GOV.UK's Search and Content APIs (and Ofcom and NHS England, as
# the Sunday pull does). About 1.3 s a text, four at a time: 30 days is
# about 3,000 texts, 15 to 20 minutes. Then the raw archive and the store.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-GOV.UK backfill}"
export PYTHONUNBUFFERED=1
rc=0
# Exits 1 on any gap and writes the gap lines for the coming edition; what
# it stored still publishes.
python3 tools/govuk_docs.py --since-days "${GOVUK_SINCE_DAYS:-30}" || rc=1
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || exit 1
python3 tools/db_state.py --push || exit 1
exit $rc
