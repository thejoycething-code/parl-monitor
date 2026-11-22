#!/bin/bash
# The overnight division watches, paired (13 November 2026, Chris: "Build
# all"): the US and Australian watches woke separately within 20 minutes of
# each other (us 01:40 and 04:40, au 01:20 and 06:20), each with its own lock,
# clone update and raw publish. Now one job at 01:35 (Tuesday to Friday) and
# 06:15 (Tuesday to Saturday) London; no Saturday 01:35, since hr-weekly holds
# the lock 01:30 to about 03:35 and on 14 November the watch gave up after
# its two hours in the queue. The US watch every time (the House's last vote fell
# 21:00-01:00 London on 45 of 72 days, 02:00-04:00 on 5), the Australian one
# Tuesday to Friday (OpenAustralia posts a sitting day 22:05-00:05 London).
# Each member's raw publish is deferred to the one at the end
# (MINI_CHAIN_DEFER=1); a failed member does not stop the other.
#
# mini_run: no-store   (neither watch reads or writes the store)
# mini_run: chain au-division-watch us-division-watch
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026, Chris: "Build all of this"): in a lane, its members' deferred
# publishes are deferred to the save, which merges and publishes once under
# the lock. MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
DOW="${CHAIN_WEEKDAY:-$(TZ=Europe/London date +%u)}"
failed=
member() {
  local name=$1 started=$SECONDS
  echo "== $name"
  env -u GITHUB_WORKFLOW MINI_CHAIN_DEFER=1 bash "jobs/$name.sh"
  local rc=$?
  echo "== $name: exit $rc in $(( SECONDS - started ))s"
  [ "$rc" -eq 0 ] || failed="$failed $name"
}
case "$DOW" in 2|3|4|5) member au-division-watch ;; esac
member us-division-watch
python3 tools/raw_state.py --push || failed="$failed raw-publish"
if [ -n "$failed" ]; then
  echo "overnight watch: failed:$failed"
  exit 1
fi
