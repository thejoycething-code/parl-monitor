#!/bin/bash
# Pause every Mini job, or resume them (14 November 2026, for moving ~/runner
# to the external SSD; any other maintenance that needs the runner quiet).
#
#   tools/mini_pause.sh pause [MAX_WAIT_S]   take every lock (writers', judge,
#                                            read-only, deploy, each lane) as
#                                            each comes free; returns once all
#                                            are held, exit 1 at MAX_WAIT_S
#                                            (default 7200) with what is held
#   tools/mini_pause.sh status               who holds what
#   tools/mini_pause.sh resume               let go of every lock the pause holds
#
# A held lock is a lock directory whose pid is a live `sleep` this script
# started (locks/pause.pid), so mini_run's stale-lock check leaves it alone.
# Jobs that start meanwhile queue as usual and run on resume; one that queues
# for more than its LOCK_WAIT (2 h) gives up with its usual failure DM. Never
# kills a running job: a pause waits for it to finish.
set -u
RUNNER="${RUNNER_HOME:-$HOME/runner}"
LOCKS="$RUNNER/locks"
PAUSE_PID="$LOCKS/pause.pid"
LANES_COLLECT="${MINI_COLLECT_LANES:-2}"
LANES_BACKFILL="${MINI_BACKFILL_LANES:-16}"

locks() {   # every lock a job can hold
  echo "$LOCKS/state"
  for s in judge readonly deploy; do echo "$LOCKS/state-$s"; done
  for i in $(seq 1 "$LANES_COLLECT"); do echo "$LOCKS/state-collect-$i"; done
  for i in $(seq 1 "$LANES_BACKFILL"); do echo "$LOCKS/state-backfill-$i"; done
  for d in "$LOCKS"/state-*; do [ -d "$d" ] && echo "$d"; done
}

holder() { cat "$1/pid" 2>/dev/null; }

sleeper() {
  local p
  p=$(cat "$PAUSE_PID" 2>/dev/null)
  if [ -n "$p" ] && kill -0 "$p" 2>/dev/null; then echo "$p"; return; fi
  # A long sleep in a session of its own: it outlives this script.
  nohup perl -MPOSIX -e 'POSIX::setsid(); exec("sleep", "86400") or die' >/dev/null 2>&1 < /dev/null &
  echo $! > "$PAUSE_PID"
  echo $!
}

case "${1:-status}" in
  pause)
    max=${2:-7200}
    mkdir -p "$LOCKS"
    me=$(sleeper)
    start=$(date +%s)
    said=
    while :; do
      left=0
      for l in $(locks | sort -u); do
        [ "$(holder "$l")" = "$me" ] && continue
        if mkdir "$l" 2>/dev/null; then
          echo "$me" > "$l/pid"; echo "pause" > "$l/job"
          echo "  held ${l##*/}"
          continue
        fi
        p=$(holder "$l")
        if [ -n "$p" ] && ! kill -0 "$p" 2>/dev/null; then
          rm -rf "$l"; continue          # stale: taken on the next round
        fi
        left=$((left + 1))
        case " $said " in
          *" $l "*) ;;
          *) echo "  waiting for ${l##*/} ($(cat "$l/job" 2>/dev/null), pid $p)"; said="$said $l" ;;
        esac
      done
      [ "$left" -eq 0 ] && { echo "paused: every lock is held (pid $me); resume with: tools/mini_pause.sh resume"; exit 0; }
      if [ $(( $(date +%s) - start )) -ge "$max" ]; then
        echo "not paused yet after ${max}s: $left lock(s) still busy; what is held stays held (resume lets go)"
        exit 1
      fi
      sleep 10
    done ;;
  resume)
    me=$(cat "$PAUSE_PID" 2>/dev/null)
    [ -n "$me" ] || { echo "no pause to resume"; exit 0; }
    for l in $(locks | sort -u); do
      [ "$(holder "$l")" = "$me" ] && rm -rf "$l" && echo "  let go of ${l##*/}"
    done
    kill "$me" 2>/dev/null
    rm -f "$PAUSE_PID"
    echo "resumed: queued jobs take the locks now" ;;
  status)
    me=$(cat "$PAUSE_PID" 2>/dev/null)
    for l in $(locks | sort -u); do
      [ -d "$l" ] || { echo "  ${l##*/}: free"; continue; }
      p=$(holder "$l")
      if [ -n "$me" ] && [ "$p" = "$me" ]; then echo "  ${l##*/}: held by the pause"
      else echo "  ${l##*/}: $(cat "$l/job" 2>/dev/null) (pid $p)"; fi
    done ;;
  *) echo "usage: $0 pause [MAX_WAIT_S] | status | resume"; exit 2 ;;
esac
