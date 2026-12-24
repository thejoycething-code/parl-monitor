#!/bin/bash
# What the held state roll calls were on, filled back on the Mac Mini (20
# December 2026; Chris: "work on scoring them and all of the other issues").
# Two steps, both resumable:
#   1. tools/us_states_texts.py --docs: re-reads the Open States bulk file of
#      every session holding a bill on our ground with a roll call, and keeps
#      ONLY those bills' links to their versions, amendments and digests
#      (uss_documents). About 316 files of 2 to 170 MB, most held votes first.
#   2. tools/amendment_text.py --cc uss: for each roll call the judge has not
#      given a side, reads the amendment its motion names and the bill's digest
#      or text (src/amendtext_uss.py) into amendment_text; the judge is offered
#      those votes again on its own. Arizona asks 120 s between requests.
# Rerun it until the report shows nothing left; a run's budget is
# TEXTS_BUDGET seconds per step (default 3 hours).
#
#   cd ~ && JOB_TIMEOUT=28800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     us-states-texts-backfill >> ~/runner/logs/us-states-texts-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US states texts backfill}"
export PYTHONUNBUFFERED=1
BUDGET="${TEXTS_BUDGET:-10800}"
python3 tools/raw_state.py --pull || exit 1
rc=0
# Kansas's totals-only roll calls by name first (tools/us_states_ks_votes.py,
# a few dozen requests; the weekly does it too): exit 3 is a gap, not a failure.
r=0
python3 tools/us_states_ks_votes.py || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=1; fi
# Wyoming's roll calls whose names overran the tally (tools/us_states_wy_votes.py).
r=0
python3 tools/us_states_wy_votes.py || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=1; fi
# Montana, Alaska and Virginia's totals-only roll calls by name (22 December 2026);
# Wisconsin's from its journals, read through the GitHub relay (24 December 2026).
for st in mt ak va wi; do
  r=0
  python3 tools/us_states_${st}_votes.py || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=1; fi
done
python3 tools/us_states_texts.py --docs --budget-seconds "$BUDGET" || rc=1
# Texts the cloud read for the states that refuse the Mini (Nevada, North
# Carolina, Tennessee; tools/us_states_cloud_texts.py), before reading the rest.
python3 tools/us_states_cloud_texts.py --import || rc=1
r=0
python3 tools/amendment_text.py --cc uss --budget-seconds "$BUDGET" || r=$?
# Exit 3: texts that could not be read are gaps, said in the log; not a failure.
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=1; fi
python3 tools/us_states_texts.py --report || true
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
