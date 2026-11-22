#!/bin/bash
# After the Mac Mini's Monday publish has committed: queue the Deploy tracker
# ON THE MINI (jobs/deploy-tracker.sh), which rebuilds the vote tracker, runs
# the suite as its gate and deploys the committed partner_site/ to Vercel.
# tools/mini_run.sh runs this only when the publish pushed a commit.
#
# Not GitHub's Deploy tracker any more (22 October 2026: Chris, "go ahead with
# 1-3" -- repo going private, Actions minutes; the suite alone cost 15-35
# runner minutes a deploy). .github/workflows/deploy-tracker.yml stays as the
# manual fallback.
#
# QUEUED, NOT INLINE, AND NOT WAITED FOR. This runs while the Monday publish
# still HOLDS the state lock (mini_run.sh step 5b), so calling mini_run.sh
# deploy-tracker here and waiting would wait on our own lock until LOCK_WAIT
# gave up. Instead a second mini_run starts in the background, takes a ticket
# in the lock's FIFO queue and runs as soon as this job lets go, as its own
# job: its own log (logs/deploy-tracker.log), commit, time limit and failure
# DM. It gets its own session (POSIX setsid) so launchd, which kills what is
# left of the Monday publish's process group when that job ends, leaves it be.
set -eo pipefail
cd "$(dirname "$0")/.."
RUNNER="${RUNNER_HOME:-$HOME/runner}"
mkdir -p "$RUNNER/logs"
# The Monday plist's JOB_TIMEOUT (75 minutes) is the publish's, not ours.
JOB_TIMEOUT="${DEPLOY_JOB_TIMEOUT:-3600}" nohup perl -MPOSIX -e 'POSIX::setsid(); exec(@ARGV) or die "exec: $!"' \
  bash "$PWD/tools/mini_run.sh" deploy-tracker \
  >> "$RUNNER/logs/deploy-tracker.log" 2>&1 < /dev/null &
echo "  Deploy tracker queued on the Mini behind this job (pid $!; log $RUNNER/logs/deploy-tracker.log)"
