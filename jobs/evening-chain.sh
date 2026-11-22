#!/bin/bash
# The weeknight evening chain (13 November 2026, Chris: "Build all"). Five
# jobs that ran within an hour of each other, each with its own lock, clone
# update, raw publish and commit, now run back to back under ONE of each:
#
#   division-watch      Mon-Thu (was 22:00; its 19:00 and Friday slots stay)
#   vote-briefs-daily   Mon-Fri (was 21:40; its 06:40 slots stay)
#   day-sweep           Mon-Fri (was 22:00; its 08:00 slots stay)
#   ie-division-watch   Tue-Thu (was 22:50; its 07:50 slots stay)
#   us-division-watch   Mon-Fri (was 22:40; last, so the House has the most
#                       time to finish; the overnight-watch 01:35 run follows)
#
# Each member runs as its own script with its own pipeline name, and its
# publishes are DEFERRED (MINI_CHAIN_DEFER=1: tools/raw_state.py and
# tools/db_state.py --push only stamp the member's heartbeat). The chain
# publishes the raw archive, then the store, once at its end. A member that
# fails does not stop the others; the chain fails at the end, after publishing.
#
# mini_run: chain division-watch vote-briefs-daily day-sweep ie-division-watch us-division-watch
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026, Chris: "Build all of this"): in a lane, its members' deferred
# publishes are deferred to the save, which merges and publishes once under
# the lock. MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Day sweep}"   # the chain's own publish: the sweep's heartbeat
DOW="${CHAIN_WEEKDAY:-$(TZ=Europe/London date +%u)}"       # 1 Monday .. 7 Sunday
failed=
member() {
  local name=$1 started=$SECONDS
  echo "== $name"
  env -u GITHUB_WORKFLOW MINI_CHAIN_DEFER=1 bash "jobs/$name.sh"
  local rc=$?
  echo "== $name: exit $rc in $(( SECONDS - started ))s"
  [ "$rc" -eq 0 ] || failed="$failed $name"
}
case "$DOW" in 1|2|3|4) member division-watch ;; esac
member vote-briefs-daily
member day-sweep
case "$DOW" in 2|3|4) member ie-division-watch ;; esac
member us-division-watch
python3 tools/raw_state.py --push || failed="$failed raw-publish"
python3 tools/db_state.py --push || failed="$failed store-publish"
if [ -n "$failed" ]; then
  echo "evening chain: failed:$failed"
  exit 1
fi
