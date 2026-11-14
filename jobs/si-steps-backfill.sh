#!/bin/bash
# SI steps backfill on the Mac Mini, BY HAND (18 October 2026): refresh every
# stored statutory instrument from Parliament's procedure record
# (tools/refresh_si_steps.py), then the raw archive and the store. For a week
# whose Sunday pull ran before the weekly sweep stored the steps; the next
# Sunday pull keeps them current itself.
#
#   launchd one-shot (see docs/mac-mini.md), or on the Mini's own Terminal:
#   ~/runner/parl-monitor/tools/mini_run.sh si-steps-backfill
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-SI steps backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
python3 tools/refresh_si_steps.py || rc=1

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
