#!/bin/bash
# Run one scheduled job on the Mac Mini (docs/mac-mini-runner.md, step 2).
#
#     tools/mini_run.sh <job>        # runs jobs/<job>.sh
#
# The Mini goes first and GitHub is the backup: GitHub's cron starts runs
# hours late or not at all (Division watch ran 17 of ~35 times in Sep-Oct),
# so launchd calls this at the slot's time and each workflow skips itself
# when MINI_LAST_<JOB> says the Mini already ran.
#
# It works in its OWN clone (~/runner/parl-monitor), never in ~/parl-monitor,
# so a session's half-finished edits never ride along with a data commit.
# The lock is the Mini's version of the parl-monitor-state concurrency group:
# one job at a time touches the runner clone and the store.
#
# Optional, in ~/runner/env (not in the repo):
#     HC_<JOB>=https://hc-ping.com/...   heartbeat per job (Chris creates it)
#     RUNNER_REF=<branch>                test a branch instead of main
set -u
# Everything runs inside main(): bash reads a script as it goes, and step 2
# rewrites this very file when it updates the clone. The first run on the Mini
# (9 October) ran half the old wrapper that way. A function is read whole
# before it runs, so the file can change underneath it.
main() {
SELF_SUM=$(shasum "$0" | cut -c1-40)
JOB="${1:?usage: mini_run.sh <job>}"
RUNNER="${RUNNER_HOME:-$HOME/runner}"
CLONE="$RUNNER/parl-monitor"
LOCK="$RUNNER/locks/state"
JOB_TIMEOUT="${JOB_TIMEOUT:-3600}"   # seconds
# Exported: a job sizes its collectors' budgets from it (tools/collector_budget.sh).
export JOB_TIMEOUT
# THE TODAY PAGE (A1, 22 November 2026; Chris's pick from the monitor ideas
# board): a DM that is not urgent goes to data/today/ for the staff site's
# Today page instead of Slack (src/today_feed.py, src/publish.py slack_dm).
# Failures, disk warnings, live debates and alerts due within a day still DM.
# TODAY_PAGE=0 in ~/runner/settings sends every DM as before.
export TODAY_PAGE="${TODAY_PAGE:-1}"
export MINI_JOB="$JOB"
# Seconds to queue behind another job. TWO HOURS (9 Oct 2026, 44 jobs on the
# Mini): Day sweep and Division watch both start at 22:00 Mon-Thu, and four
# country weeklies fall within an hour on Saturday afternoons. A Mini run that
# waits is still hours ahead of the GitHub backup; a dead holder is taken over
# at once, and every holder is bounded by its own JOB_TIMEOUT.
LOCK_WAIT="${LOCK_WAIT:-7200}"
export PATH="$RUNNER/venv/bin:$HOME/.local/bin:/Library/Frameworks/Python.framework/Versions/3.14/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"
# TEMPORARY FILES ON THE DATA VOLUME (15 December 2026). Jobs started over
# SSH have no TMPDIR, so Python's tempfile, gh downloads and mktemp wrote to
# /tmp on the internal disk; with many lanes at once it filled (05:40 London:
# a raw archive pull and the history pool's counts file failed with "No space
# left on device"). ~/runner/tmp is made beside the writers' clone's target
# (the SSD) and linked, as new lanes are; whatever in it is two days old is
# cleared. MINI_KEEP_TMPDIR=1 keeps the caller's TMPDIR.
if [ "${MINI_KEEP_TMPDIR:-0}" != 1 ]; then
  if [ ! -e "$RUNNER/tmp" ] && [ -L "$RUNNER/parl-monitor" ]; then
    tmp_home=$(dirname "$(cd "$RUNNER/parl-monitor" && pwd -P)")
    mkdir -p "$tmp_home/tmp" && ln -s "$tmp_home/tmp" "$RUNNER/tmp" 2>/dev/null
  fi
  if [ -d "$RUNNER/tmp" ]; then
    export TMPDIR="$RUNNER/tmp/"
    find "$RUNNER/tmp/" -mindepth 1 -maxdepth 1 -mtime +2 -exec rm -rf {} + 2>/dev/null
  fi
fi
# THE SECRETS FROM PROTON PASS (22 November 2026; Chris: "Yes, as proposed").
# With the marker ~/runner/secrets-from-pass, tools/mini_secrets.sh (the
# writers' clone's copy) rebuilds config/secrets.yaml, ~/runner/env and the
# Google key from Pass before anything reads them. A failure keeps the last
# good files, DMs once a day, and the job carries on: a Proton outage or an
# expired PAT never stops the Monday publish. No marker: nothing changes.
if [ -e "$RUNNER/secrets-from-pass" ] && [ -f "$RUNNER/parl-monitor/tools/mini_secrets.sh" ]; then
  secrets_rc=0
  bash "$RUNNER/parl-monitor/tools/mini_secrets.sh" || secrets_rc=$?
  # 3: started over SSH, where the Keychain is locked, with a good copy under
  # a week old: logged by mini_secrets.sh, no DM (22 November 2026).
  if [ "$secrets_rc" -ne 0 ] && [ "$secrets_rc" -ne 3 ]; then
    day=$(date -u +%Y-%m-%d)
    if [ "$(cat "$RUNNER/secrets-state/alerted" 2>/dev/null)" != "$day" ]; then
      echo "$day" > "$RUNNER/secrets-state/alerted"
      ( cd "$RUNNER/parl-monitor" &&
        FAILED_WORKFLOW="Mini: secrets from Proton Pass" \
        FAILED_STEP="refresh before $JOB (running on the last good copy from $(cat "$RUNNER/secrets-state/last-good" 2>/dev/null || echo never))" \
        FAILED_DETAIL="$(cat "$RUNNER/secrets-state/last-error" 2>/dev/null)" \
        FAILED_RUN_URL="Mac Mini log: $RUNNER/logs/$JOB.log" \
        python3 tools/alert_failure.py ) || true
    fi
  fi
fi
# Export everything ~/runner/env sets (24 November 2026). Since the secrets
# came from Proton Pass (22 November), tools/mini_secrets.sh writes plain
# NAME='value' lines with no "export", so Python jobs could not see them:
# mcp-sync stopped with "PM_SYNC_DSN is not set" on 23 and 24 November.
# set -a exports whatever the file sets, in either format.
if [ -f "$RUNNER/env" ]; then set -a; . "$RUNNER/env"; set +a; fi
# In-country routes (docs/geo-routes.md; Chris, 10 December 2026): start the Tor
# exits config/geo_routes.yaml names and export GEO_PROXY_<CC> for those that are up.
# No tor installed, or GEO_ROUTES=0: nothing changes and routed hosts fail as before.
if [ "${GEO_ROUTES:-1}" = 1 ] && [ -x "$CLONE/tools/geo_tor.sh" ] && command -v tor >/dev/null 2>&1; then
  mkdir -p "$RUNNER/logs"
  (cd "$CLONE" && tools/geo_tor.sh ensure) >>"$RUNNER/logs/geo-tor.log" 2>&1 || true
  eval "$(cd "$CLONE" && tools/geo_tor.sh env | sed 's/^/export /')"
fi
REF="${RUNNER_REF:-main}"
UPPER=$(echo "$JOB" | tr 'a-z-' 'A-Z_')
STARTED=$(date -u +%Y-%m-%dT%H:%M:%SZ)
# The limit goes in the start line (17 December 2026): a hand-run backfill's
# JOB_TIMEOUT is set on its command line and recorded nowhere else, so
# tools/stall_check.py called uk-courts-backfill (six hours) hung at four.
echo "$STARTED mini_run $JOB (ref $REF, timeout ${JOB_TIMEOUT}s)"

STAGE=start
TICKET=
# A collect/save phase (step 0c) is this job's own: a wrapper for another job
# started from inside one (monday-publish.after.sh queues the deploy) or a
# re-queue of this one starts afresh.
if [ "${COLLECT_FOR:-}" != "$JOB" ] || [ -n "${COLLECT_FRESH:-}" ]; then
  unset COLLECT_PHASE COLLECT_RC COLLECT_STAGE COLLECT_FOR COLLECT_FRESH
fi
fail() {
  echo "  FAILED at $STAGE: $*"
  [ -n "$TICKET" ] && rm -f "$TICKET"
  [ -d "$LOCK" ] && [ "$(cat "$LOCK/pid" 2>/dev/null)" = "$$" ] && rm -rf "$LOCK"
  hc="HC_$UPPER"; [ -n "${!hc:-}" ] && curl -fsS -m 10 --retry 3 "${!hc}/fail" >/dev/null
  # Never let the alerter mask the failure: it prints when Slack is down.
  # A run that fails before step 2b (a new lane's clone, a failed clone or
  # update) has no config/secrets.yaml of its own, so its DM went nowhere:
  # it alerts from the writers' clone, which always has the Slack token.
  alert_dir="$CLONE"
  { [ -f "$alert_dir/tools/alert_failure.py" ] && [ -e "$alert_dir/config/secrets.yaml" ]; } \
    || alert_dir="$RUNNER/parl-monitor"
  ( cd "$alert_dir" 2>/dev/null &&
    FAILED_DETAIL="$([ -n "$*" ] && echo "$*"; tail -n 15 "${JOBLOG:-/dev/null}" 2>/dev/null)" \
    FAILED_WORKFLOW="Mini: $JOB${JUDGE_PHASE:+ ($JUDGE_PHASE phase)}${COLLECT_PHASE:+ ($COLLECT_PHASE phase)}" FAILED_STEP="$STAGE" \
    FAILED_RUN_URL="Mac Mini log: $RUNNER/logs/$JOB.log" \
    python3 tools/alert_failure.py )
  exit 1
}

# 0. READ-ONLY jobs (12 November 2026, Chris: "Do 1, 2, 4 and 5"). A job
# whose script says "# mini_run: read-only" reads the PUBLISHED store and
# never publishes one (health, coverage, mcp-sync). It does not need the
# writers' clone or their lock, and queueing there cost about 3 hours a week
# (5-12 November: health 1.2 h behind the deploy, so the 07:30 DM came late).
# It runs in a clone of its own, ~/runner/readonly, under a lock of its own,
# pulls the published store there and commits only what it writes itself
# (coverage: data/coverage-state.json), with the same pull-rebase-push as
# any job. The marker is read from the writers' clone, so a job turns
# read-only from the run after the change reaches the Mini.
LOCK_SUFFIX=
if grep -q '^# mini_run: read-only' "$CLONE/jobs/$JOB.sh" 2>/dev/null; then
  CLONE="$RUNNER/readonly"
  LOCK_SUFFIX=-readonly
  LOCK="$RUNNER/locks/state$LOCK_SUFFIX"
  echo "  read-only job: own clone ($CLONE) and lock; writers are not waited for"
fi
# 0a. A LANE OF ITS OWN (14 November 2026; Chris: "build both"). A job whose
# script says "# mini_run: own-lane NAME" never PUBLISHES the store (it may
# read it, build pages, deploy, push the raw archive, whose sidecar merges
# per folder): the deploy tracker, which held the writers' lock for 10 to 50
# minutes every weekday morning while it built and shipped the site. It runs
# in ~/runner/lane-NAME under locks/state-NAME, like the read-only jobs, and
# commits what it writes with the same pull-rebase-push, except that a
# conflict on a file a writer committed meanwhile goes to the writer's copy
# (-X ours: the upstream side of a rebase), since a writer's page is built
# from a store at least as new. Its first run starts its raw archive as an
# APFS clone of the writers' (no extra disk) and pulls only what differs.
# MINI_OWN_LANE=0 runs it in the writers' lane as before.
PULL_X=()
LANE=$(sed -n 's/^# mini_run: own-lane \([a-z][a-z0-9-]*\)$/\1/p' "$CLONE/jobs/$JOB.sh" 2>/dev/null | head -n 1)
if [ -z "$LOCK_SUFFIX" ] && [ -n "$LANE" ] && [ "${MINI_OWN_LANE:-1}" != 0 ]; then
  WRITERS_CLONE="$CLONE"
  CLONE="$RUNNER/lane-$LANE"
  LOCK_SUFFIX="-$LANE"
  LOCK="$RUNNER/locks/state$LOCK_SUFFIX"
  PULL_X=(-X ours)
  echo "  own lane ($LANE): own clone ($CLONE) and lock; writers are not waited for"
fi

# 0b. A JUDGE SCORES OUTSIDE THE LOCK (14 November 2026; Chris: "restructure
# the judge to score outside the lock and then take the lock briefly to save
# the results"). A job whose script says "# mini_run: score-outside-lock"
# (the stance pass, the vote verdicts, the country session judges) spends
# hours of Claude time scoring and seconds saving, yet held the writers' lock
# throughout, so it queued behind the history backfills and often gave up at
# LOCK_WAIT. Now it runs twice:
#   SCORE: this wrapper again with JUDGE_PHASE=score, in a clone of its own
#     (~/runner/judge) under a lock of its own (judges queue behind judges,
#     never behind writers): the published store is pulled there as a COPY,
#     the job scores against it, and tools/session_judge.sh stages every
#     scored queue in ~/runner/judge-stage/<job>/ (tools/judge_stage.py).
#     Nothing is committed or published from the copy. JUDGE_SCORE_TIMEOUT
#     (default: the job's JOB_TIMEOUT) bounds it.
#   SAVE: then this run carries on as any writer, with JUDGE_PHASE=save and
#     JOB_TIMEOUT=JUDGE_SAVE_TIMEOUT (2700 s): the lock, the store, and the
#     job, which applies the staged queues (tools/judge_stage.py apply, each
#     item vetted against the real store) and then rebuilds and publishes as
#     it always did. Minutes under the lock instead of hours.
# A save that does not happen (lock wait, power cut) loses nothing: the
# queues stay staged, the next score phase replays them onto its copy so
# they are not scored twice, and the next save applies them.
# MINI_JUDGE_SPLIT=0 runs the job the old way, all under the writers' lock.
# The mark is read from the writers' clone OR from the clone this wrapper was
# started from: the writers' clone only moves when a job takes the lock, so a
# judge started from an up-to-date ~/runner/judge splits at once even while a
# long backfill holds the lock (14 November 2026).
# A run that ALREADY holds the writers' lock (an older wrapper took it and
# step 2 re-ran this one) does not split: scoring now would hold the lock for
# hours, so it runs the old way, one pass, and the next run splits.
if [ -z "${LOCK_SUFFIX:-}" ] && [ "${MINI_JUDGE_SPLIT:-1}" != 0 ] &&
   [ "$(cat "$LOCK/pid" 2>/dev/null)" != "$$" ] &&
   grep -qs '^# mini_run: score-outside-lock' "$CLONE/jobs/$JOB.sh" \
     "$(cd "$(dirname "$0")/.." 2>/dev/null && pwd)/jobs/$JOB.sh"; then
  export JUDGE_STAGE="$RUNNER/judge-stage/$JOB"
  mkdir -p "$JUDGE_STAGE"
  case "${JUDGE_PHASE:-}" in
    score)
      CLONE="$RUNNER/judge"
      LOCK_SUFFIX=-judge
      LOCK="$RUNNER/locks/state$LOCK_SUFFIX"
      echo "  score phase: own clone ($CLONE) and lock; its store is a copy, never published" ;;
    save) ;;   # the save phase again, after step 2 found a newer wrapper
    *)
      echo "  scoring outside the writers' lock first, then saving under it"
      JUDGE_PHASE=score JOB_TIMEOUT="${JUDGE_SCORE_TIMEOUT:-$JOB_TIMEOUT}" bash "$0" "$JOB"
      src=$?
      [ "$src" -eq 0 ] || echo "  the score phase ended with exit $src; saving whatever it staged"
      export JUDGE_PHASE=save
      JOB_TIMEOUT="${JUDGE_SAVE_TIMEOUT:-2700}"
      export JOB_TIMEOUT
      echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) mini_run $JOB: save phase (JOB_TIMEOUT ${JOB_TIMEOUT}s)" ;;
  esac
fi

# 0c. COLLECTORS WORK OUTSIDE THE LOCK (14 November 2026; Chris: "Can we
# start running jobs simultaneously now", "let's focus on the longer term
# one"). A job whose script says "# mini_run: collect-outside-lock" spends
# hours fetching and minutes publishing, yet held the writers' lock for all
# of it: a Brazil speeches step kept the edition publish, the vote briefs and
# two weeklies waiting for four hours that morning. Now it runs twice, as the
# judges do (step 0b):
#   COLLECT: this wrapper again with COLLECT_PHASE=collect, in one of
#     MINI_COLLECT_LANES (default 2) collect lanes (~/runner/lane-collect-N,
#     each its own clone and lock; the least busy is taken), or for a
#     *-backfill one of MINI_BACKFILL_LANES (default 4) of its own
#     (~/runner/lane-backfill-N), so collectors run side by side, never wait
#     for writers, and never wait behind a backfill. A backfill in its lane
#     does not yield (step 2b): it holds no lock anyone else needs. The
#     published store is pulled there as a COPY with change capture on (tools/collect_stage.py
#     begin, src/store_delta.py); the job runs as ever, its store and raw
#     publishes deferred; then what it changed (store rows, raw files, repo
#     files) is staged in ~/runner/collect-stage/<job>/. Nothing is
#     committed or published from the lane.
#   SAVE: then this run carries on as a writer with COLLECT_PHASE=save and
#     JOB_TIMEOUT=COLLECT_SAVE_TIMEOUT (5400 s): the lock, the latest store,
#     and tools/collect_save.sh in place of the job: merge every staged
#     change, publish the raw archive and the store, commit. Minutes under
#     the lock instead of hours.
# A save that does not happen loses nothing: the stage waits for the next
# save. A stage the merge refuses (src/store_delta Conflict) queues the job
# again the old way (MINI_COLLECT=0). Less than MINI_COLLECT_MIN_FREE_GB
# (default 15) free on the disk, or MINI_COLLECT=0: the old way, one pass
# under the lock. A run that already holds the writers' lock does not split.
# 0d. Free disk (tools/disk_check.py, 14 November 2026: 27 GB to 8 GB in an
# afternoon, unsaid): under DISK_WARN_GB (20) a DM names the largest folders,
# at most once in six hours. In the background; it deletes nothing.
# DISK_CHECK=0 turns it off.
if [ "${DISK_CHECK:-1}" != 0 ] && [ -z "${COLLECT_PHASE:-}${JUDGE_PHASE:-}" ] &&
   [ -f "$(dirname "$0")/disk_check.py" ] && mkdir -p "$RUNNER/logs" "$RUNNER/locks"; then
  RUNNER_HOME="$RUNNER" nohup python3 "$(dirname "$0")/disk_check.py" --alert \
    >> "$RUNNER/logs/disk-check.log" 2>&1 < /dev/null &
fi

COLLECT_LANE=; COLLECT_POOL=; COLLECT_LANES=
if [ -z "${LOCK_SUFFIX:-}" ] && [ "${MINI_COLLECT:-1}" != 0 ] && [ -z "${JUDGE_PHASE:-}" ] &&
   [ "$(cat "$LOCK/pid" 2>/dev/null)" != "$$" ] &&
   grep -qs '^# mini_run: collect-outside-lock' "$CLONE/jobs/$JOB.sh" \
     "$(cd "$(dirname "$0")/.." 2>/dev/null && pwd)/jobs/$JOB.sh"; then
  # The lanes live where the writers' clone does: on the SSD since 15
  # November 2026, while ~/runner itself (and its logs) stays internal.
  free_kb=$(df -Pk "$RUNNER/parl-monitor/." 2>/dev/null | awk 'NR==2 {print $4}')
  case "$free_kb" in ''|*[!0-9]*) free_kb=0 ;; esac
  free_gb=$(( free_kb / 1048576 ))
  if [ -z "${COLLECT_PHASE:-}" ] && [ "$free_gb" -lt "${MINI_COLLECT_MIN_FREE_GB:-15}" ]; then
    echo "  only ${free_gb} GB free: collecting under the writers' lock this time (the old way)"
  else
    export COLLECT_STAGE="$RUNNER/collect-stage/$JOB"
    mkdir -p "$COLLECT_STAGE"
    case "${COLLECT_PHASE:-}" in
      collect)
        # The least busy collect lane: free first, then the shortest queue.
        # Backfills have lanes of their own (MINI_BACKFILL_LANES, default 4),
        # so a scheduled job never waits behind a four-hour backfill. Four,
        # not two (22 November 2026): on 19 November the nightly history
        # drain held lane 1 and the Brazil speeches drain lane 2, both for
        # over three hours, so us-states-ar-backfill and gt-diario-backfill
        # each queued behind one and gave up at LOCK_WAIT with nothing done.
        case "$JOB" in
          # Sixteen (22 December 2026, Chris: "ensure the Mini is running at
          # capacity"): threads had been launching with MINI_BACKFILL_LANES=13
          # to 18 by hand, and a backfill launched with the default waited
          # behind four busy lanes while the processor sat 68% idle. Each lane
          # is its own clone and store copy (APFS clones: little disk).
          *-backfill) pool=backfill; lanes="${MINI_BACKFILL_LANES:-16}" ;;
          *) pool=collect; lanes="${MINI_COLLECT_LANES:-}"
             # Four collect lanes once the backfills are done (16 December
             # 2026, Chris: "Four collection lanes instead of two once the
             # backfills finish"): two while any backfill lane is busy, so
             # the Mini and the sites it reads are not asked twice as hard.
             if [ -z "$lanes" ]; then
               lanes=4
               for bl in "$RUNNER"/locks/state-backfill-*/pid; do
                 bpid=$(cat "$bl" 2>/dev/null)
                 if [ -n "$bpid" ] && kill -0 "$bpid" 2>/dev/null; then lanes=2; break; fi
               done
             fi ;;
        esac
        # A lane of its own (13 December 2026): a short, frequent backfill
        # whose source sets the pace, not our lanes. mx-senate-backfill reads
        # about 100 SIL pages every two hours; behind four-hour backfills its
        # 01:20 slot did not start until 07:17 and the slots between were lost.
        # "# mini_run: lane-pool NAME" gives the job one lane, NAME-1, that no
        # other job shares.
        own_pool=$(sed -n 's/^# mini_run: lane-pool \([a-z][a-z0-9]*\)$/\1/p' "$CLONE/jobs/$JOB.sh" 2>/dev/null | head -n 1)
        # MINI_LANE_POOL=NAME puts one run in pool NAME instead (22 December
        # 2026): a job sharing a pool with another that reads a different site
        # (uk-tribunals on gov.uk behind ni-tribunals on its NI host) need not
        # wait. Two jobs on ONE site stay in one pool.
        case "${MINI_LANE_POOL:-}" in ''|*[!a-z0-9]*) ;; *) own_pool="$MINI_LANE_POOL" ;; esac
        [ -n "$own_pool" ] && { pool="$own_pool"; lanes=1; }
        # A re-exec (step 2) already holds its lane: the same PID, the same lane.
        best=1; best_load=
        for i in $(seq 1 "$lanes"); do
          [ "$(cat "$RUNNER/locks/state-$pool-$i/pid" 2>/dev/null)" = "$$" ] && { best=$i; break; }
          load=$(ls -1 "$RUNNER/locks/queue-$pool-$i" 2>/dev/null | wc -l | tr -d ' ')
          lpid=$(cat "$RUNNER/locks/state-$pool-$i/pid" 2>/dev/null)
          [ -n "$lpid" ] && kill -0 "$lpid" 2>/dev/null && load=$(( load + 1 ))
          if [ -z "$best_load" ] || [ "$load" -lt "$best_load" ]; then best=$i; best_load=$load; fi
        done
        COLLECT_LANE="$pool-$best"
        COLLECT_POOL="$pool"; COLLECT_LANES="$lanes"
        # A backfill's collect waits for a lane, not for the writers: it
        # holds up no one while it waits, and nobody waits on it. Two hours
        # was the writers' rule; on 19 November 2026 us-states-ar-backfill
        # and gt-diario-backfill each gave up after two hours behind
        # four-hour backfills in both lanes (Asana: "lock failures").
        [ "$pool" = backfill ] && LOCK_WAIT="${MINI_BACKFILL_LANE_WAIT:-21600}"
        WRITERS_CLONE="$CLONE"
        CLONE="$RUNNER/lane-$COLLECT_LANE"
        LOCK_SUFFIX="-$COLLECT_LANE"
        LOCK="$RUNNER/locks/state$LOCK_SUFFIX"
        echo "  collect phase: lane $COLLECT_LANE ($CLONE), its own lock; its store is a copy, never published" ;;
      save) ;;   # the save phase again, after step 2 found a newer wrapper
      *)
        echo "  collecting outside the writers' lock first, then saving under it"
        export COLLECT_FOR="$JOB"
        COLLECT_PHASE=collect STEP_ASIDE_RC=7 bash "$0" "$JOB"
        COLLECT_RC=$?
        # The same backfill already queued or running elsewhere (step 1):
        # nothing collected here, so nothing to save either.
        [ "$COLLECT_RC" -eq 7 ] && exit 0
        # The collect phase failed (its own DM went out: fail() exits 1) and
        # nothing is staged, this run's or an earlier one's: a save would only
        # say "nothing staged" and send a second DM for the same failure
        # (19-20 November 2026, both backfills' lock failures).
        if [ "$COLLECT_RC" -eq 1 ] &&
           ! python3 "$(dirname "$0")/collect_stage.py" count >/dev/null 2>&1; then
          echo "  the collect phase failed and nothing is staged: no save phase"
          exit 1
        fi
        [ "$COLLECT_RC" -eq 0 ] || echo "  the collect phase ended with exit $COLLECT_RC; saving whatever it staged"
        export COLLECT_RC
        export COLLECT_PHASE=save
        export COLLECT_JOB_TIMEOUT="$JOB_TIMEOUT"
        # Ninety minutes, not 45 (11 December 2026): a save with tens of thousands
        # of raw files to place was killed at 2,700 s as its store uploaded, and
        # the next, with the same files and more, would have been too.
        JOB_TIMEOUT="${COLLECT_SAVE_TIMEOUT:-5400}"
        export JOB_TIMEOUT
        echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) mini_run $JOB: save phase (JOB_TIMEOUT ${JOB_TIMEOUT}s)" ;;
    esac
  fi
fi

# 1. The lock, first in, first out (11 October 2026). mkdir is atomic; macOS
# has no flock. A bare mkdir poll is not a queue: on 10 October at-weekly
# arrived at 02:00 UTC and waited 7,200 s while hr-weekly,
# latam-courts-backfill, be-weekly and us-division-watch took the lock ahead
# of it. So each waiter writes a ticket in locks/queue, named by its arrival
# (microseconds since the epoch) and its PID, holding its job name. Only the
# oldest LIVE ticket may take the lock; a ticket whose process is gone (or
# whose PID now belongs to something that is not mini_run) is removed (and
# since 14 November 2026 a *-backfill ticket ranks behind every other). The
# holder removes its ticket once it has the lock. A lock whose owner is dead
# is stale (a crash or a power cut) and the head of the queue takes it over.
# LOCK_WAIT is counted from this job's own arrival.
STAGE=lock
QUEUE="$RUNNER/locks/queue${LOCK_SUFFIX:-}"
LOCK_POLL="${LOCK_POLL:-15}"   # seconds between looks; the tests shorten it
mkdir -p "$RUNNER/locks" "$QUEUE" "$RUNNER/logs"
arrived=$(date +%s)
queue_live() {   # the live tickets, oldest first; dead ones are removed
  for qt in $(LC_ALL=C ls -1 "$QUEUE" 2>/dev/null); do
    qpid=${qt##*-}
    [ "$qpid" = "$$" ] && { echo "$qt"; continue; }
    if kill -0 "$qpid" 2>/dev/null; then
      case "$(ps -p "$qpid" -o command= 2>/dev/null)" in *mini_run*) echo "$qt"; continue ;; esac
    fi
    echo "  dropped the ticket of pid $qpid ($(cat "$QUEUE/$qt" 2>/dev/null)): not running" >&2
    rm -f "$QUEUE/$qt" "$RUNNER/locks/queue-keys${LOCK_SUFFIX:-}/$qt"
  done
}
# Scheduled jobs before backfills (14 November 2026): a re-queued or hand-run
# *-backfill ticket keeps arrival order among backfills, but every other
# waiter goes ahead of it. On 14 November the 06:15 overnight-watch queued
# behind three history-backfill tickets that had arrived first, and each
# backfill that took the lock worked its ten minutes before yielding to it.
# Saves first of all (14 November 2026): a judge's or collector's save phase
# (JUDGE_PHASE / COLLECT_PHASE=save, ticket "<job> (save)") holds the lock
# for minutes, so it goes ahead of jobs that hold it for an hour. That
# morning ni-weekly's save, the first, queued behind ten whole jobs.
# But not for ever (11 December 2026): with fifteen backfill lanes there is
# always another save, and the 06:31 edition-publish and vote-briefs-daily
# were still waiting at 08:10. A scheduled job that has waited QUEUE_AGED
# seconds takes its turn among the saves, by arrival.
QUEUE_AGED="${QUEUE_AGED:-1800}"
queue_ranked() {   # the live tickets on stdin: saves and long-waiting jobs, scheduled jobs, backfills; each kind oldest first
  tickets=$(cat)
  aged_before=$(printf '%017d' $(( ($(date +%s) - QUEUE_AGED) * 1000000 )))
  for want in save other backfill; do
    for qt in $tickets; do
      case "$(cat "$QUEUE/$qt" 2>/dev/null)" in
        *" (save)") [ "$want" = save ] && echo "$qt" ;;
        *-backfill) [ "$want" = backfill ] && echo "$qt" ;;
        *) kind=other; [[ "${qt%%-*}" < "$aged_before" ]] && kind=save
           [ "$want" = "$kind" ] && echo "$qt" ;;
      esac
    done
  done
}
queue_jobs() {   # job names of the tickets given on stdin, comma-separated
  out=
  while read -r qt; do
    [ -n "$qt" ] && out="${out:+$out, }$(cat "$QUEUE/$qt" 2>/dev/null)"
  done
  echo "${out:-none}"
}
# ONE COPY OF A BACKFILL IN THE QUEUE (14 November 2026): four extra
# history-backfill tickets waited at once that morning (re-queues of yields
# and hand runs on top of the nightly). A *-backfill whose settings match a
# live waiter's exactly steps aside, exit 0: the waiter does the same work.
# Its settings are its environment less the wrapper's own and the shell's
# (job_key); a different HB_COUNTRY, PROVINCES or clock is different work.
KEYS="$RUNNER/locks/queue-keys${LOCK_SUFFIX:-}"
job_key() {
  env | LC_ALL=C sort | grep -vE '^(MINI_YIELD_COUNT|MINI_JOB_STARTED|STEP_ASIDE_RC|MINI_YIELD_FLAG|MINI_YIELD_QUEUE|MINI_YIELD_AFTER|MINI_RUN_FRESH|PUBLISH_GUARD|PM_HOST_BREAKER|GH_TOKEN|JUDGE_STAGE|JUDGE_PHASE|PWD|OLDPWD|SHLVL|_|SSH_[A-Z_]*|TERM[A-Za-z_]*|TMPDIR|XPC_[A-Z_]*|__CF[A-Za-z_]*|LaunchInstanceID|SECURITYSESSIONID|COMMAND_MODE|LOGNAME|USER|HOME|SHELL|MAIL|LANG|LC_[A-Z]*|PATH)=' \
    | shasum | cut -c1-40
}
# Across EVERY queue and every holder (14 November 2026, evening): with
# collect lanes the same backfill could wait in the writers' queue, a lane's
# queue and run in another lane at once (three history-backfill copies at
# 17:58-18:20). A holder notes its key in its lock ($LOCK/key).
same_backfill() {   # "pid N" of a live waiter or holder with this key, else nothing
  for kf in "$RUNNER"/locks/queue-keys*/* "$RUNNER"/locks/state*/key; do
    [ -f "$kf" ] && [ "$(cat "$kf" 2>/dev/null)" = "$1" ] || continue
    case "$kf" in
      */key) kp=$(cat "$(dirname "$kf")/pid" 2>/dev/null) ;;
      *) kp=${kf##*-} ;;
    esac
    [ -n "$kp" ] && [ "$kp" != "$$" ] && kill -0 "$kp" 2>/dev/null && { echo "pid $kp"; return; }
  done
}
MYKEY=
trap '[ -n "$TICKET" ] && rm -f "$TICKET" "$KEYS/${TICKET##*/}"' EXIT
said=
while :; do
  # A re-run of a newer wrapper (step 2) keeps the PID, so the lock is still
  # ours: it takes no ticket and never queues a second time.
  [ "$(cat "$LOCK/pid" 2>/dev/null)" = "$$" ] && break
  if [ -z "$TICKET" ]; then
    # A save never steps aside: it merges what its own collect staged.
    case "$JOB${COLLECT_PHASE:+:$COLLECT_PHASE}${JUDGE_PHASE:+:$JUDGE_PHASE}" in
      *:save) ;;
      *-backfill|*-backfill:collect)
        MYKEY="$JOB $(job_key)"
        mkdir -p "$KEYS"
        twin=$(same_backfill "$MYKEY")
        if [ -n "$twin" ]; then
          echo "  already queued or running with the same settings ($twin); this copy steps aside"
          exit "${STEP_ASIDE_RC:-0}"
        fi ;;
    esac
    TICKET="$QUEUE/$(perl -MTime::HiRes=time -e 'printf "%017d", time() * 1000000')-$$"
    [ -n "$MYKEY" ] && echo "$MYKEY" > "$KEYS/${TICKET##*/}"
  fi
  if [ "${JUDGE_PHASE:-}" = save ] || [ "${COLLECT_PHASE:-}" = save ]; then
    tlabel="$JOB (save)"
  else
    tlabel="$JOB"
  fi
  [ -f "$TICKET" ] || echo "$tlabel" > "$TICKET"   # (again, if something removed it)
  live=$(queue_live | queue_ranked)
  if [ "$(echo "$live" | head -n 1)" = "${TICKET##*/}" ]; then
    mkdir "$LOCK" 2>/dev/null && break
    owner=$(cat "$LOCK/pid" 2>/dev/null)
    if [ -n "$owner" ] && ! kill -0 "$owner" 2>/dev/null; then
      echo "  stale lock from pid $owner ($(cat "$LOCK/job" 2>/dev/null)); taking it"
      rm -rf "$LOCK"; continue
    fi
  fi
  # A COLLECT WAITER TAKES WHICHEVER LANE FREES FIRST (22 November 2026).
  # Its lane is picked once, at arrival (step 0c); when that lane's holder
  # is a four-hour backfill and the other lane comes free first, the waiter
  # moves there instead of waiting out the long one.
  if [ -n "${COLLECT_LANE:-}" ] && [ -n "${COLLECT_POOL:-}" ]; then
    moved=
    for i in $(seq 1 "${COLLECT_LANES:-2}"); do
      cand="$COLLECT_POOL-$i"
      [ "$cand" = "$COLLECT_LANE" ] && continue
      cpid=$(cat "$RUNNER/locks/state-$cand/pid" 2>/dev/null)
      [ -n "$cpid" ] && kill -0 "$cpid" 2>/dev/null && continue
      [ -d "$RUNNER/locks/state-$cand" ] && [ -z "$cpid" ] && continue   # being taken right now
      cq="$RUNNER/locks/queue-$cand"; busy=
      for qt in $(LC_ALL=C ls -1 "$cq" 2>/dev/null); do
        qpid=${qt##*-}
        if kill -0 "$qpid" 2>/dev/null; then
          case "$(ps -p "$qpid" -o command= 2>/dev/null)" in *mini_run*) busy=1; break ;; esac
        fi
      done
      [ -n "$busy" ] && continue
      echo "  lane $COLLECT_LANE is busy and lane $cand is free: moving there"
      rm -f "$TICKET" "$KEYS/${TICKET##*/}"; TICKET=
      COLLECT_LANE="$cand"
      CLONE="$RUNNER/lane-$COLLECT_LANE"
      LOCK_SUFFIX="-$COLLECT_LANE"
      LOCK="$RUNNER/locks/state$LOCK_SUFFIX"
      QUEUE="$RUNNER/locks/queue$LOCK_SUFFIX"
      KEYS="$RUNNER/locks/queue-keys$LOCK_SUFFIX"
      mkdir -p "$QUEUE"
      said=; moved=1; break
    done
    [ -n "$moved" ] && continue
  fi
  ahead=$(echo "$live" | sed "/^${TICKET##*/}\$/,\$d" | queue_jobs)
  holder=$(cat "$LOCK/job" 2>/dev/null); holder=${holder:-none}
  # In a lane, say which lane and since when (22 November 2026): "holder:
  # history-backfill" read as the writers' lock, and no one could tell which
  # of two history runs it was.
  if [ -n "${COLLECT_LANE:-}" ] && [ "$holder" != none ]; then
    since=$(date -u -r "$LOCK" +%d-%H:%MZ 2>/dev/null)
    holder="$holder (lane $COLLECT_LANE${since:+, since $since})"
  fi
  # Say we queued BEFORE deciding to give up: the clock is whole seconds,
  # so a first look that crosses a second boundary could reach LOCK_WAIT
  # and fail with the log never showing the job had queued at all.
  [ -z "$said" ] && echo "  queued for the lock; ahead of us: $ahead; holder: $holder"
  said=1
  waited=$(( $(date +%s) - arrived ))
  [ "$waited" -ge "$LOCK_WAIT" ] &&
    fail "waited ${waited}s; ahead of us when we gave up: $ahead; holder: $holder"
  sleep "$LOCK_POLL"
done
echo $$ > "$LOCK/pid"; echo "$JOB" > "$LOCK/job"
[ -n "$MYKEY" ] && echo "$MYKEY" > "$LOCK/key"
[ -n "$TICKET" ] && rm -f "$TICKET" "$KEYS/${TICKET##*/}"
TICKET=

# 1b. Say so on GitHub: MINI_RUN_<JOB> makes every GitHub trigger of this job
# skip while it is set (tools/mini_check.py), a hand dispatch included. The
# publish log stops a run that starts after another has published, never
# two at once: both read "not yet published", and both would post (Monday
# publish, 9 October 2026). Not set for a branch test. If it cannot be set,
# nothing runs here, and GitHub's backup does the slot.
marked=
cleanup() {
  [ -n "$TICKET" ] && rm -f "$TICKET"
  [ -n "$marked" ] && gh variable delete "MINI_RUN_$UPPER" -R thejoycething-code/parl-monitor >/dev/null 2>&1
  [ "$(cat "$LOCK/pid" 2>/dev/null)" = "$$" ] && rm -rf "$LOCK"
  [ -n "${YIELD_FLAG:-}" ] && requeue_yielded
  return 0
}
trap cleanup EXIT
if [ "$REF" = main ] && [ "${JUDGE_PHASE:-}" != score ] && [ "${COLLECT_PHASE:-}" != collect ]; then
  STAGE="mark running"
  # Three tries, 20 s apart: a transient GitHub 5xx must not kill a whole run.
  for _try in 1 2 3; do
    gh variable set "MINI_RUN_$UPPER" --body "$STARTED" -R thejoycething-code/parl-monitor >/dev/null && break
    [ "$_try" -eq 3 ] && fail "gh variable set MINI_RUN_$UPPER"
    sleep 20
  done
  marked=1
fi

# 2. Bring the clone up to date. The clone is ours alone: an unfinished
# rebase or uncommitted edits are leftovers of a crashed run. Local COMMITS
# are kept, so data a crashed run committed but never pushed goes out now.
STAGE="update clone"
# A NEW CLONE GOES WHERE THE WRITERS' CLONE IS (15 November 2026). Since
# the SSD move ~/runner is an internal folder whose entries link to the SSD
# (docs/mac-mini.md); a lane made straight in ~/runner landed on the
# internal disk (lane-deploy, 13 GB, filled it to 11 GB free) and could not
# clone the store there. So when the writers' clone is a link, the new
# folder is made beside its target and linked into ~/runner.
if [ -n "${LOCK_SUFFIX:-}" ] && [ ! -e "$CLONE" ] && [ -L "$RUNNER/parl-monitor" ]; then
  data_home=$(dirname "$(cd "$RUNNER/parl-monitor" && pwd -P)")
  mkdir -p "$data_home/${CLONE##*/}" && ln -s "$data_home/${CLONE##*/}" "$CLONE" \
    && echo "  made ${CLONE##*/} on the data volume ($data_home) and linked it"
fi
if [ -n "${LOCK_SUFFIX:-}" ] && [ ! -d "$CLONE/.git" ]; then
  echo "  first run in $CLONE: cloning it"
  # Borrows the writers' git objects (step 2a): seconds, not 0.7 GB.
  if [ "${MINI_SHARED_GIT:-1}" != 0 ] && [ -d "$RUNNER/parl-monitor/.git/objects" ]; then
    git clone -q --reference "$RUNNER/parl-monitor" \
      "$(git -C "$RUNNER/parl-monitor" remote get-url origin)" "$CLONE" \
      || fail "git clone into $CLONE"
  else
    git clone -q "$(git -C "$RUNNER/parl-monitor" remote get-url origin)" "$CLONE" \
      || fail "git clone into $CLONE"
  fi
  # (A collect lane's archive is set up below, on every run.)
  if [ "${COLLECT_PHASE:-}" != collect ] && [ -n "${WRITERS_CLONE:-}" ] && [ -d "$WRITERS_CLONE/data/raw" ]; then
    mkdir -p "$CLONE/data"
    cp -cR "$WRITERS_CLONE/data/raw" "$CLONE/data/" 2>/dev/null \
      && echo "  raw archive started as a clone of the writers' copy" \
      || { rm -rf "$CLONE/data/raw"; echo "  raw archive: no APFS clone here; the pull fetches it"; }
  fi
fi
# 2b. THE SECRETS, IN EVERY CLONE (15 November 2026). config/secrets.yaml is
# gitignored, so a new lane's clone had none: the deploy lane's failure DM
# that day had no Slack token and went nowhere. A clone without the file
# links to the writers' copy.
if [ -n "${LOCK_SUFFIX:-}" ] && [ ! -e "$CLONE/config/secrets.yaml" ] \
   && [ -f "$RUNNER/parl-monitor/config/secrets.yaml" ]; then
  mkdir -p "$CLONE/config" && ln -s "$RUNNER/parl-monitor/config/secrets.yaml" "$CLONE/config/secrets.yaml" \
    && echo "  linked config/secrets.yaml from the writers' clone"
fi
# 2a. ONE GIT OBJECT STORE (14 November 2026). Every other clone (lanes,
# judge, read-only, deploy) borrows the writers' clone's git objects
# (objects/info/alternates) and keeps only the ones it fetched since: each
# kept a full 0.6 to 0.8 GB copy of the history. An older clone is converted
# once (git repack -l keeps only its own objects). History on main is never
# rewritten, so nothing a clone borrows is pruned from the writers' clone.
# NEVER delete or re-clone ~/runner/parl-monitor without deleting the other
# clones too (they re-clone on their next run). MINI_SHARED_GIT=0: off.
WRITERS_GIT="$RUNNER/parl-monitor/.git"
if [ -n "${LOCK_SUFFIX:-}" ] && [ "${MINI_SHARED_GIT:-1}" != 0 ] && [ -d "$WRITERS_GIT/objects" ] &&
   [ -d "$CLONE/.git/objects" ] && [ ! -s "$CLONE/.git/objects/info/alternates" ] &&
   [ "$(cd "$CLONE" && pwd -P)" != "$(cd "$RUNNER/parl-monitor" && pwd -P)" ]; then
  mkdir -p "$CLONE/.git/objects/info"
  echo "$(cd "$WRITERS_GIT/objects" && pwd -P)" > "$CLONE/.git/objects/info/alternates"
  # A failed repack leaves the clone's own packs in place: it then simply
  # keeps its own objects. Once it succeeded, the borrowing must stay.
  if git -C "$CLONE" repack -a -d -l -q; then
    git -C "$CLONE" prune-packed 2>/dev/null
    echo "  git objects now borrowed from the writers' clone ($(du -sh "$CLONE/.git" 2>/dev/null | cut -f1) of its own)"
  else
    rm -f "$CLONE/.git/objects/info/alternates"
    echo "  could not borrow the writers' git objects; this clone keeps its own"
  fi
fi
# A collect lane (step 0c) starts EVERY run from clones of the writers' raw
# archive and store shards, and clears them, with its store, once its work
# is staged (step 3c). 14 November 2026, first trial: two lanes kept theirs
# between runs and cost 16 GB of real disk (27 GB free fell to 11 GB): each
# lane's raw (12 GB) outgrew the writers' (8.7 GB, pruned to 30 days), and a
# store copy (2.7 GB) sat in each idle lane. An APFS clone costs only the
# files the job writes; the pull then fetches only shards published since.
#
# THE OLDER DAYS ARE LINKS (11 December 2026). The archive reached 1.27
# million files and cloning them took 20 to 50 minutes a run; and a lane,
# holding no record of what the Mini trimmed (RAW_KEEP_DAYS), downloaded some
# 80 old folders back each time. A job writes today's folder (src/http.py) and only reads the older ones, so a
# lane clones the last two days and the undated folders (member-photos), and
# links each older day to the writers' own. tools/raw_state.py leaves a
# linked folder alone (never pulled into, never pushed), collect_stage.py
# does not look inside one, and rm -rf takes the link, not what it names.
# MINI_RAW_LINKS=0: clone them all, as before.
lane_raw() {   # writers' data/raw, lane's data/raw
  local f name yesterday linked=0 cloned=0
  yesterday=$(date -u -v-1d +%Y-%m-%d 2>/dev/null || date -u -d yesterday +%Y-%m-%d) || return 1
  mkdir -p "$2" || return 1
  for f in "$1"/*; do
    [ -e "$f" ] || continue
    name=${f##*/}
    case "$name" in
      [0-9][0-9][0-9][0-9]-[0-9][0-9]-[0-9][0-9])
        if [[ "$name" < "$yesterday" ]] && [ "${MINI_RAW_LINKS:-1}" != 0 ]; then
          ln -s "$(cd "$f" && pwd -P)" "$2/$name" || return 1
          linked=$((linked + 1)); continue
        fi ;;
    esac
    # A file the writers' job replaces mid-copy fails it: once more, then the
    # pull fetches that folder alone.
    if cp -cR "$f" "$2/" 2>/dev/null || cp -cR "$f" "$2/" 2>/dev/null; then
      cloned=$((cloned + 1))
    else
      rm -rf "$2/$name"; echo "  data/raw/$name: not cloned here; the pull fetches it"
    fi
  done
  echo "  data/raw: $cloned recent or undated folder(s) cloned from the writers' copy, $linked older day(s) linked to it"
}
if [ "${COLLECT_PHASE:-}" = collect ] && [ -n "${WRITERS_CLONE:-}" ]; then
  mkdir -p "$CLONE/data"
  rm -rf "$CLONE/data/raw"
  if [ -d "$WRITERS_CLONE/data/raw" ]; then
    lane_raw "$WRITERS_CLONE/data/raw" "$CLONE/data/raw" \
      || { rm -rf "$CLONE/data/raw"; echo "  data/raw: no APFS clone here; the pull fetches it"; }
  fi
  for d in .shard-cache; do
    rm -rf "$CLONE/data/$d"
    [ -d "$WRITERS_CLONE/data/$d" ] || continue
    cp -cR "$WRITERS_CLONE/data/$d" "$CLONE/data/" 2>/dev/null \
      && echo "  data/$d starts as a clone of the writers' copy" \
      || { rm -rf "$CLONE/data/$d"; echo "  data/$d: no APFS clone here; the pull fetches it"; }
  done
fi
# A LANE'S PULL COPIES FROM THE WRITERS' ARCHIVE (16 December 2026). Today's
# folder moves with every save, so a lane's clone of it never matched the
# published digest, and the pull downloaded the whole day from GitHub: 2.7 GB,
# up to 40 minutes a Canada job, holding up other saves. With the seed set,
# tools/raw_state.py takes the writers' copy whenever the writers hold the
# published digest (and only added files since). RAW_PULL_SEED= (empty) to
# download as before.
if [ -n "${WRITERS_CLONE:-}" ] && [ "$WRITERS_CLONE" != "$CLONE" ] \
   && [ -d "$WRITERS_CLONE/data/raw" ] && [ -z "${RAW_PULL_SEED+x}" ]; then
  export RAW_PULL_SEED="$WRITERS_CLONE/data/raw"
fi
# EVERY lane's store starts as a copy-on-write clone of the last published
# store the writers held (second trial, 14 November 2026: a collect lane's
# own 2.7 GB store took free disk to the 15 GB floor; the judge and
# read-only clones kept 2.7 GB copies of their own). The writers' clone
# keeps that copy, cache/store-published, as an APFS clone of its store
# taken after each pull and each publish (snapshot_store, below), so later
# writes to the writers' store never reach it. A clone costs only the pages
# a job changes. db_state --pull keeps it only if it hashes to the published
# store, and otherwise fetches as before. A read-only or own lane whose
# store already is that one keeps its own; a collect lane or a judge's score
# phase changes its copy every run, so it always starts afresh.
SNAP="$RUNNER/cache/store-published"
# Newer to the nanosecond: macOS's bash 3.2 compares `-nt` to the whole
# second, so a store rewritten in the second of its pull looked unchanged
# (14 November 2026, test_mini_run_snapshot on the Mini).
newer_than() {
  python3 -c 'import os,sys; sys.exit(0 if os.stat(sys.argv[1]).st_mtime_ns > os.stat(sys.argv[2]).st_mtime_ns else 1)' "$1" "$2" 2>/dev/null
}
snapshot_store() {   # in the writers' clone, after a pull or a publish
  [ -z "${LOCK_SUFFIX:-}" ] && [ -f data/parl-monitor.db ] && [ -f data/.store-pulled ] || return 0
  [ -e data/parl-monitor.db-journal ] || [ -e data/parl-monitor.db-wal ] && return 0
  newer_than data/parl-monitor.db data/.store-pulled && return 0   # changed, not published
  rm -rf "$SNAP.tmp" && mkdir -p "$SNAP.tmp" || return 0
  if cp -c data/parl-monitor.db "$SNAP.tmp/parl-monitor.db" 2>/dev/null; then
    for f in .store-pulled .store-local.json; do
      [ -f "data/$f" ] && cp -p "data/$f" "$SNAP.tmp/$f"
    done
    rm -rf "$SNAP" && mv "$SNAP.tmp" "$SNAP"
  else
    rm -rf "$SNAP.tmp"   # no APFS clone here: lanes pull as before
  fi
}
if [ -n "${LOCK_SUFFIX:-}" ] && [ -f "$SNAP/parl-monitor.db" ]; then
  fresh=
  case "${COLLECT_PHASE:-}${JUDGE_PHASE:-}" in collect|score) fresh=1 ;; esac
  [ -f "$CLONE/data/parl-monitor.db" ] || fresh=1
  [ "$(tail -n 1 "$CLONE/data/.store-pulled" 2>/dev/null)" = "$(tail -n 1 "$SNAP/.store-pulled" 2>/dev/null)" ] || fresh=1
  if [ -n "$fresh" ]; then
    mkdir -p "$CLONE/data"
    rm -f "$CLONE/data/parl-monitor.db" "$CLONE/data/parl-monitor.db-wal" \
      "$CLONE/data/parl-monitor.db-shm" "$CLONE/data/parl-monitor.db-journal"
    if cp -c "$SNAP/parl-monitor.db" "$CLONE/data/parl-monitor.db" 2>/dev/null; then
      for f in .store-pulled .store-local.json; do
        rm -f "$CLONE/data/$f"
        [ -f "$SNAP/$f" ] && cp -p "$SNAP/$f" "$CLONE/data/$f"
      done
      echo "  store starts as a clone of the last published store (kept only if it is still the published one)"
    else
      rm -f "$CLONE/data/parl-monitor.db"
    fi
  fi
fi
cd "$CLONE" || fail "no runner clone at $CLONE"
git rebase --abort >/dev/null 2>&1
git reset -q --hard HEAD
git fetch -q origin "$REF" || fail "git fetch"
# Untracked leftovers that origin now TRACKS block the checkout and rebase
# below ("untracked working tree files would be overwritten"). On 17 October
# 2026 fr-weekly lost the store race, left its briefs, editions and profiles
# uncommitted, GitHub's backup committed the same paths, and every Mini job
# after it failed here for 31 hours until the files were moved by hand. Move
# them aside (never delete: the copy on origin wins, these are kept for a look).
STRANDED=$(git ls-files --others --exclude-standard -z | while IFS= read -r -d '' f; do
  git cat-file -e "origin/$REF:$f" 2>/dev/null && printf '%s\n' "$f"
done)
if [ -n "$STRANDED" ]; then
  SDIR="$RUNNER/stranded-$(date -u +%Y-%m-%dT%H%M)-$JOB"
  printf '%s\n' "$STRANDED" | while IFS= read -r f; do
    mkdir -p "$SDIR/$(dirname "$f")" && mv "$f" "$SDIR/$f"
  done
  echo "  moved $(printf '%s\n' "$STRANDED" | wc -l | tr -d ' ') untracked file(s) that origin/$REF now tracks to $SDIR"
fi
git checkout -q "$REF" 2>/dev/null || git checkout -q -b "$REF" "origin/$REF" || fail "checkout $REF"
git rebase -q "origin/$REF" || { git rebase --abort; fail "rebase onto origin/$REF"; }
# The staff site's build output is the deploy's alone (23 October 2026). A
# deploy leaves its pages in partner_site/ (the country folders, vote briefs,
# packs), and a weekly that commits partner_site/ for its own page swept them
# all in: au-weekly committed 739 of them at 01:39 that morning, without the
# search index that lists them, and the next deploy's suite stopped. Untracked
# files there are rebuilt by every deploy, so they go before each job.
git clean -q -fd -- partner_site
[ -f "jobs/$JOB.sh" ] || fail "no jobs/$JOB.sh on $REF"
# The update brought a different wrapper: run that one instead, holding the lock.
if [ -z "${MINI_RUN_FRESH:-}" ] && [ "$(shasum tools/mini_run.sh | cut -c1-40)" != "$SELF_SUM" ]; then
  echo "  the wrapper changed; re-running the new one"
  trap - EXIT
  MINI_RUN_FRESH=1 exec bash "$CLONE/tools/mini_run.sh" "$JOB"
fi

STAGE="fetch the store"
GH_TOKEN=$(gh auth token) || fail "gh is not signed in"
export GH_TOKEN
# A job that never touches the store says so with a "mini_run: no-store"
# line in its script, and runs without one. Its store is set ASIDE, not
# deleted (13 November 2026): deleting it made the next job download all 48
# shards (579 MB, 2.5 min) even when nothing had been published since, as the
# 06:45 deploy did after vote-briefs-daily. The next job that wants the store
# puts it back, and db_state --pull keeps it only if it still hashes to the
# published store (already_current); anything else is pulled as before.
KEPT="$RUNNER/cache/store-kept"
STORE_FILES="parl-monitor.db .store-pulled .store-local.json"
# A no-store job's SAVE still needs the store when a stage it is saving
# holds store changes (15 November 2026: the Mexico history shards' GitHub
# runs staged rows, and all three saves stopped at "there is no store here").
NO_STORE=
if grep -q '^# mini_run: no-store' "jobs/$JOB.sh"; then
  NO_STORE=1
  if [ "${COLLECT_PHASE:-}" = save ] && python3 tools/collect_stage.py wants-store; then
    echo "  a no-store job, but its staged change holds store rows: fetching the store to save it"
    NO_STORE=
  fi
fi
if [ -n "$NO_STORE" ] && [ "${COLLECT_PHASE:-}" = collect ]; then
  # A no-store job in a collect lane (the overnight watch, 14 November
  # 2026): the lane's copy goes; the writers' set-aside is not the lane's.
  echo "  no store needed"
  rm -f data/parl-monitor.db data/parl-monitor.db-wal data/parl-monitor.db-shm \
    data/.store-pulled data/.store-local.json
elif [ -n "$NO_STORE" ]; then
  echo "  no store needed"
  if [ -f data/parl-monitor.db ]; then
    rm -rf "$KEPT" && mkdir -p "$KEPT"
    for f in $STORE_FILES; do
      [ -e "data/$f" ] && mv -f "data/$f" "$KEPT/$f"
    done
    echo "  the store waits in cache/store-kept for the next job"
  fi
  rm -f data/.store-pulled data/parl-monitor.db
else
  # Not into a collect lane: the store set aside is the writers' (step 0c).
  if [ "${COLLECT_PHASE:-}" != collect ] && [ ! -e data/parl-monitor.db ] && [ -f "$KEPT/parl-monitor.db" ]; then
    for f in $STORE_FILES; do
      [ -e "$KEPT/$f" ] && mv -f "$KEPT/$f" "data/$f"
    done
    echo "  put back the store a no-store job set aside"
  fi
  [ "${COLLECT_PHASE:-}" = collect ] || rm -rf "$KEPT"
  python3 tools/db_state.py --pull || fail "db_state --pull"
  snapshot_store
fi
# The score phase's copy (step 0b) gets the queues staged but not yet saved,
# so they are not offered to the judge a second time.
if [ "${JUDGE_PHASE:-}" = score ]; then
  STAGE="replay staged queues"
  python3 tools/judge_stage.py replay || :   # 4: nothing staged; a failure only risks a re-score the save refuses
fi
# The collect phase's copy (step 0c): change capture on before the job runs.
if [ "${COLLECT_PHASE:-}" = collect ]; then
  STAGE="change capture"
  python3 tools/collect_stage.py begin || fail "collect_stage.py begin"
fi

# The hosts that refused us in this job (src/http.py, "a host that refuses us
# is closed for the run", 22 October 2026): each collector step adds a host it
# closes, and the steps after it do not ask that host again. Emptied here, so
# a host closed today is asked afresh by the next job.
mkdir -p "$RUNNER/breaker"
export PM_HOST_BREAKER="$RUNNER/breaker/$JOB.json"
rm -f "$PM_HOST_BREAKER"
# One pace per host across every job on the Mini (src/http.py shared_gap,
# 14 November 2026): collectors now run side by side (step 0c), and two
# jobs reading one parliament must not ask it twice as often.
export PM_HOST_PACE_DIR="$RUNNER/hostpace"
# Time on the wire against time waiting, per host, for every collector
# process (src/http.py fetch_report; 16 December 2026): one JSON line each,
# summed by tools/fetch_stats.py to plan daily sweeps of every parliament.
export PM_FETCH_STATS="${PM_FETCH_STATS:-$RUNNER/logs/fetch-stats.jsonl}"
# What each URL answered last time (src/http_validators.py, 16 December
# 2026): measures byte-identical re-downloads per host, and sends conditional
# requests to the hosts in config/conditional-hosts.txt. On the SSD.
export PM_HTTP_VALIDATORS="${PM_HTTP_VALIDATORS:-$RUNNER/cache/http-validators.db}"

# 2b. A backfill YIELDS the lock (12 November 2026, Chris: "Do that fix
# now"): a hand-run backfill with a four-hour clock held the lock from 10:37
# to 13:05 and the deploy and Sunday pull behind it gave up at LOCK_WAIT. A
# *-backfill job gets MINI_YIELD_QUEUE; its budget checks (src/drain.py
# Budget, tools/mini_yield.py between steps) stop it once a job that is not
# a backfill queues, it publishes what it read, and step 5c queues it again
# behind that job with the same settings. MINI_YIELD=0 turns it off (a
# night run nobody waits on). At most MINI_YIELD_MAX (8) re-queues a chain.
case "$JOB" in
  *-backfill)
    # Not a split judge (step 0b): its score phase holds no writers' lock,
    # and its save phase is minutes.
    # Nor a collect lane or a save (step 0c): neither holds the lock for long.
    if [ "${MINI_YIELD:-1}" != 0 ] && [ -z "${JUDGE_PHASE:-}" ] && [ -z "${COLLECT_PHASE:-}" ]; then
      export MINI_YIELD_QUEUE="$QUEUE"
      YIELD_FLAG="$RUNNER/locks/yielded-$JOB-$$"
      export MINI_YIELD_FLAG="$YIELD_FLAG"
      # When the job's own work began (14 November 2026): a shell loop asks
      # tools/mini_yield.py, a NEW process each time, so "ten minutes of
      # work first" must count from here, not from that process's start.
      export MINI_JOB_STARTED="$(date +%s)"
      rm -f "$YIELD_FLAG"
      echo "  backfill: yields the lock to any other job that queues (MINI_YIELD=0 to hold it)"
    fi ;;
esac

# 5c. A backfill that yielded (step 2b) queues again, in a session of its
# own, with the same environment (PROVINCES, MINUTES, ...): its ticket is
# newer than the waiting job's, so that job takes the lock first. Called from
# cleanup(), on EVERY exit: a backfill that yielded and then failed (gaps it
# counts as a failure, a refused publish) is queued again too.
requeue_yielded() {
  if [ -n "$YIELD_FLAG" ] && [ -f "$YIELD_FLAG" ]; then
    waiting=$(cat "$YIELD_FLAG" 2>/dev/null)
    rm -f "$YIELD_FLAG"
    n=$(( ${MINI_YIELD_COUNT:-0} + 1 ))
    if [ "$n" -le "${MINI_YIELD_MAX:-8}" ]; then
      MINI_YIELD_COUNT=$n nohup perl -MPOSIX -e 'POSIX::setsid(); exec(@ARGV) or die "exec: $!"' \
        bash "$RUNNER/parl-monitor/tools/mini_run.sh" "$JOB" \
        >> "$RUNNER/logs/$JOB.log" 2>&1 < /dev/null &
      echo "  yielded to ${waiting:-a waiting job}; queued again behind it (pid $!, re-queue $n of ${MINI_YIELD_MAX:-8})"
    else
      echo "  [gap] yielded ${MINI_YIELD_MAX:-8} times; not queued again (the rest stays owed)"
    fi
  fi
}

# 3. The job, under a time limit (tools/timelimit.pl: macOS ships no
# timeout(1)). At the limit the job's whole process group is killed, not just
# its bash: a survivor holding the pipe into tee kept the lock for nine hours
# on 29 October 2026. Its output also goes to logs/<job>.last, whose tail the
# failure DM quotes.
STAGE="jobs/$JOB.sh"
JOBLOG="$RUNNER/logs/$JOB.last"
# A publish that is running when the time runs out finishes first
# (tools/timelimit.pl, PUBLISH_GUARD; 13 November 2026).
export PUBLISH_GUARD="$RUNNER/locks/publishing-$JOB"
rm -f "$PUBLISH_GUARD"
# The save phase (step 0c) runs tools/collect_save.sh in place of the job.
RUN_SCRIPT="jobs/$JOB.sh"
[ "${COLLECT_PHASE:-}" = save ] && { RUN_SCRIPT=tools/collect_save.sh; STAGE="tools/collect_save.sh ($JOB)"; }
# A backfill's drains stop short of the limit and leave the rest for the next run, so it ends
# cleanly instead of being killed (src/drain.py, JOB_DEADLINE; 18 December 2026). Scheduled jobs
# keep their own step budgets (tools/collector_budget.sh).
case "$JOB" in *-backfill) export JOB_DEADLINE=$(( $(date +%s) + JOB_TIMEOUT )) ;; esac
perl tools/timelimit.pl "$JOB_TIMEOUT" bash "$RUN_SCRIPT" 2>&1 | tee "$JOBLOG"
rc=${PIPESTATUS[0]}
job_failed=
[ "$rc" -eq 142 ] && job_failed="timed out after ${JOB_TIMEOUT}s"
[ "$rc" -ne 0 ] && [ -z "$job_failed" ] && job_failed="exit $rc"

# 3b. The score phase (step 0b) ends here: its store is a copy and its
# results are staged, so there is nothing to commit, publish or record.
if [ "${JUDGE_PHASE:-}" = score ]; then
  [ -n "$job_failed" ] && fail "$job_failed"
  echo "  score phase done: $(python3 tools/judge_stage.py count 2>/dev/null || echo 0) queue(s) staged for the save"
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) mini_run $JOB score phase done"
  exit 0
fi

# 3c. The collect phase (step 0c) ends here too: what the job changed is
# staged for the save phase, which merges and publishes it under the lock.
if [ "${COLLECT_PHASE:-}" = collect ]; then
  STAGE="stage the change"
  src=0
  python3 tools/collect_stage.py stage --job "$JOB" --rc "$rc" || src=$?
  [ "$src" -eq 0 ] || [ "$src" -eq 4 ] || fail "collect_stage.py stage (exit $src)"
  # Staged (the stage's raw files are clones of their own): the lane's copies
  # go, so an idle lane costs only its git clone (see step 2).
  rm -rf data/raw data/.shard-cache
  rm -f data/parl-monitor.db data/parl-monitor.db-wal data/parl-monitor.db-shm \
    data/.store-pulled data/.store-local.json
  echo "  collect phase: the lane's store, raw and shard copies cleared"
  [ -n "$job_failed" ] && { echo "  collect phase: the job itself: $job_failed (what it did is staged)"; exit 3; }
  echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) mini_run $JOB collect phase done"
  exit 0
fi
# 3d. A save the merge partly refused (exit 5): what it could merge is
# published; the job is queued again the old way, under the lock. The run
# still FAILS (exit 1, the failure DM) once state is committed: 18 December
# 2026, three saves refused at 07:00Z exited 0 and nobody was told.
if [ "${COLLECT_PHASE:-}" = save ] && [ "$rc" -eq 5 ]; then
  COLLECT_FRESH=1 MINI_COLLECT=0 JOB_TIMEOUT="${COLLECT_JOB_TIMEOUT:-3600}" nohup perl -MPOSIX -e 'POSIX::setsid(); exec(@ARGV) or die "exec: $!"' \
    bash "$RUNNER/parl-monitor/tools/mini_run.sh" "$JOB" \
    >> "$RUNNER/logs/$JOB.log" 2>&1 < /dev/null &
  echo "  the merge refused a stage (see conflict/ in $COLLECT_STAGE); queued again the old way (pid $!)"
  job_failed="the merge refused a stage (kept in conflict/ in $COLLECT_STAGE; queued again the old way, pid $!)"
fi
# The collect phase's own failure (a job that exits 3 for gaps, a timeout)
# is the run's failure, reported once its work is saved and committed.
if [ "${COLLECT_PHASE:-}" = save ] && [ -z "$job_failed" ] && [ "${COLLECT_RC:-0}" -ne 0 ]; then
  job_failed="collect phase: exit $COLLECT_RC"
fi

# 4. Commit data/, plus any folder the job names. EVEN WHEN THE JOB FAILED,
# as GitHub's "Commit state" steps do (if: always()): a job publishes what it
# completed before failing, and a published store or archive whose sidecar is
# never committed leaves main pointing at the old one, so every later pull
# refuses the sha. The failure is reported once state is safe (step 4b). Publishing the store and
# the raw archive is the job's own last step (db_state.py / raw_state.py --push, as on GitHub),
# and each push rewrites its sidecar. A store that changed while its
# sidecar did not was never published: committing then would go out half.
STAGE="commit state"
store_unpublished=
if newer_than data/parl-monitor.db data/.store-pulled && git diff --quiet -- data/parl-monitor.db.json; then
  store_unpublished="the job changed the store but did not publish it (db_state.py --push)${job_failed:+; the job itself: $job_failed}"
fi
[ -z "$store_unpublished" ] && snapshot_store
# A BUILD that failed commits nothing it built (22 October 2026: the first
# Mini deploy stopped at its test gate yet committed a half-built
# partner_site/mp-votes.html, 60 lines short). A job marked
# "# mini_run: build-only" writes pages, not records: on failure only the
# sidecars go in, since each records a publish that did happen.
build_failed=
if [ -n "$job_failed" ] && grep -q '^# mini_run: build-only' "jobs/$JOB.sh"; then
  build_failed=1
fi
if [ -z "$store_unpublished" ] && [ -n "$build_failed" ]; then
  for f in data/raw.json data/parl-monitor.db.json; do
    git diff --quiet -- "$f" || git add -- "$f"
  done
elif [ -n "$store_unpublished" ]; then
  # The raw archive is pushed BEFORE the store, so it may already be
  # published when the store loses its upload (9 Oct 2026: the sk backfill
  # lost to a concurrent publish, its raw-2026-10-09.tar was live, its
  # data/raw.json was never committed, and every later pull refused the
  # folder). Commit that one sidecar -- it records a publish that happened --
  # and nothing else; the store failure is reported after the push.
  git diff --quiet -- data/raw.json || git add -- data/raw.json
  # Vote briefs and their ledgers record DMs that were SENT, not the store,
  # so they go in too, together (22 October 2026). On 11 October nl-weekly
  # sent nine briefs, lost the store race and left them uncommitted; the next
  # job's reset dropped data/vote-briefs/nl.json, its `git add -A data` swept
  # the untracked briefs in, and the rerun briefed the same nine bills again.
  # The Today page's messages (data/today/) record DMs too: each stood in
  # for a DM that was not sent, so it must not be lost with the store.
  for d in data/briefs data/vote-briefs data/today data/vote-kits; do
    [ -e "$d" ] && git add -A -- "$d"
  done
else
  git add -A data
  # A job that writes outside data/ names the folder: "# mini_run: commit editions".
  for extra in $(sed -n 's/^# mini_run: commit //p' "jobs/$JOB.sh"); do
    case "$extra" in data|data/*|""|/*|*..*) continue ;; esac
    [ -e "$extra" ] && git add -A -- "$extra"
  done
fi
pushed=
if ! git diff --cached --quiet; then
  git commit -q -m "$JOB (Mini): $(date -u +%Y-%m-%dT%H:%M)Z${store_unpublished:+ (raw archive and sent briefs only; store not published)}${build_failed:+ (sidecars only; build failed)}"
  STAGE=push
  for attempt in 1 2 3 4 5 6; do
    if git pull -q --rebase --autostash "${PULL_X[@]+"${PULL_X[@]}"}" origin "$REF"; then
      git push -q origin "HEAD:$REF" && { pushed=1; break; }
    else
      git rebase --abort >/dev/null 2>&1   # never leave the tree mid-rebase
      echo "  rebase conflict (attempt $attempt)"
    fi
    sleep $(( attempt * 10 + RANDOM % 10 ))
  done
  [ -n "$pushed" ] || fail "push failed six times"
  git fetch -q origin "$REF"
  [ "$(git rev-parse HEAD)" = "$(git rev-parse FETCH_HEAD)" ] || fail "HEAD is not FETCH_HEAD after push"
  echo "  pushed $(git rev-parse --short HEAD)"
else
  echo "  nothing to commit"
fi
# A save's stages are retired only now, with the store's sidecar on main
# (tools/collect_save.sh): a power cut before this leaves them to apply again.
if [ "${COLLECT_PHASE:-}" = save ] && [ -n "${COLLECT_STAGE:-}" ] && [ -f "$COLLECT_STAGE/.published" ] \
    && [ -z "$store_unpublished" ]; then
  rm -f "$COLLECT_STAGE/.published"
  python3 tools/collect_stage.py done || echo "  save: stages not retired (they apply again harmlessly)"
fi

# 4a. A store that was not published fails the run now that the raw
# archive's sidecar (if it moved) is safely on main.
STAGE="commit state"
[ -n "$store_unpublished" ] && fail "$store_unpublished"

# 4b. Now the job's own failure, if it had one. No slot is recorded, so the
# GitHub backup runs the slot again.
STAGE="jobs/$JOB.sh"
[ -n "$job_failed" ] && fail "$job_failed"

# 5. Record the slot, so the GitHub backup skips itself. Only for main: a
# branch test must not tell production that the slot ran.
STAGE="record slot"
if [ "$REF" = main ]; then
  for _try in 1 2 3; do
    gh variable set "MINI_LAST_$UPPER" --body "$STARTED" -R thejoycething-code/parl-monitor && break
    [ "$_try" -eq 3 ] && fail "gh variable set MINI_LAST_$UPPER"
    sleep 20
  done
fi

# 5b. A job may need a step after its commit has landed: jobs/<job>.after.sh,
# run only when this run pushed a commit (Monday publish starts the Deploy
# tracker on GitHub, which ships the committed partner_site/). Its failure is
# reported, and the slot stays recorded: the work itself is done.
if [ -n "$pushed" ] && [ -f "jobs/$JOB.after.sh" ]; then
  STAGE="jobs/$JOB.after.sh"
  bash "jobs/$JOB.after.sh" || fail "exit $?"
fi

# 6. Heartbeat.
hc="HC_$UPPER"; [ -n "${!hc:-}" ] && curl -fsS -m 10 --retry 3 "${!hc}" >/dev/null
echo "$(date -u +%Y-%m-%dT%H:%M:%SZ) mini_run $JOB done"
}
main "$@"
exit $?
