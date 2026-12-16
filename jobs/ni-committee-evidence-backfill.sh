#!/bin/bash
# Northern Ireland committee evidence sessions, every session the Assembly's
# AIMS portal lists (16 December 2026, thread "Fill all remaining UK gaps"),
# BY HAND on the Mac Mini. The open data's Hansard is plenary only, so the
# store held no NI committee contribution. tools/ni_committee_evidence.py
# reads the Minutes of Evidence list and each report; re-running reads only
# reports not yet read (ni_committee_reads).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh ni-committee-evidence-backfill \
#     >> ~/runner/logs/ni-committee-evidence-backfill.log 2>&1 &
#
#     NI_EVIDENCE_SESSIONS   comma list of the form's session values (default: all)
#     NI_EVIDENCE_SECONDS    time budget (default 18000)
#     NI_EVIDENCE_ARCHIVE=1  read sessions 2009-10 to 2013-14 from the website instead
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish. Every
# fetch is archive=False, so the raw archive is neither pulled nor pushed.
# mini_run: collect-outside-lock
# mini_run: lane-pool nievidence
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the NI weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-NI committee evidence backfill}"
export PYTHONUNBUFFERED=1
rc=0
python3 tools/ni_committee_evidence.py --sessions "${NI_EVIDENCE_SESSIONS:-}" ${NI_EVIDENCE_ARCHIVE:+--archive} \
  --budget-seconds "${NI_EVIDENCE_SECONDS:-18000}" --gaps-ok || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
