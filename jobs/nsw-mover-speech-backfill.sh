#!/bin/bash
# New South Wales: the mover's second-reading speech, from the Parliament's
# Hansard API, as context for votes the judge could not read (25 December
# 2026): tools/nsw_mover_speech.py says why. On the Mac Mini, BY HAND:
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     nsw-mover-speech-backfill >> ~/runner/logs/nsw-mover-speech-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-NSW mover speeches}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/nsw_mover_speech.py ${NSW_SPEECH_ALL:+--all} --budget-seconds "${NSW_SPEECH_SECONDS:-2400}" || rc=1
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
