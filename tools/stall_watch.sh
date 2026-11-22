#!/bin/bash
# The stall watch on the Mac Mini, every 30 minutes
# (ops/launchd/net.citizengo.parlmonitor.stall-watch.plist, 20 October 2026):
# tools/stall_check.py DMs Chris any Mini run with a start line and no end past
# its JOB_TIMEOUT plus a margin, and any job holding the runner lock that long.
#
# Deliberately NOT through tools/mini_run.sh: that would queue it for the
# runner lock, and the job it most needs to see is the one holding the lock.
# It never takes the lock, never fetches, never touches the store; it reads
# ~/runner/logs and ~/runner/locks and writes only ~/runner/stall-watch.json,
# OUTSIDE the runner clone (an untracked file left in the clone stopped every
# Mini job from 17 to 18 October 2026). It runs whatever the clone has
# checked out, which every mini_run job brings up to date.
set -u
RUNNER="${RUNNER_HOME:-$HOME/runner}"
# mini_run.sh's PATH, and its ~/runner/env for the Slack credentials.
export PATH="$RUNNER/venv/bin:$HOME/.local/bin:/Library/Frameworks/Python.framework/Versions/3.14/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
[ -f "$RUNNER/env" ] && . "$RUNNER/env"
cd "$(dirname "$0")/.." || exit 0
python3 tools/stall_check.py --dm --state "$RUNNER/stall-watch.json"
exit 0
