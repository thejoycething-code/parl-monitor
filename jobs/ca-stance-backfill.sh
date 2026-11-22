#!/bin/bash
# Canada: read sitting members' and senators' own speeches and written
# questions onto the 5CA gradient, with the free session judge on the Mac
# Mini, NIGHTLY until the backlog is read and then whatever each week adds
# (9 November 2026; Chris: "Score everything and sign off. This should be
# automated."). Started by hand on 7 November for the empty sheets only.
# Since 13 November 2026 the time Canada leaves goes to the stance pass of the
# other twenty editions (tools/stance_pass.py; see THE OTHER EDITIONS below).
#
#   launchd: ops/launchd/net.citizengo.parlmonitor.ca-stance-backfill.plist
#            (23:05 London nightly, JOB_TIMEOUT 5400)
#   by hand: cd ~ && JOB_TIMEOUT=5400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#              ca-stance-backfill >> ~/runner/logs/ca-stance-backfill.log 2>&1 &
#
#     CA_SB_ONLY="commons:3,9,10;senate:1,4"
#                        only these areas, sitting members only, as
#                        tools/ca_stance.py --only (unset: EVERY area, the
#                        sitting members' and senators' items first, then
#                        everyone else's, each newest first)
#     CA_SB_CHUNK=240    items per judge call (sessions of 20); the job asks
#                        for another chunk while its time budget allows
#     JUDGE_WORKERS=12   sessions at once (tools/session_judge.sh). 12 by
#                        default (9 November 2026: Chris, "Can we run 12
#                        sessions at once?"), 240 a chunk so each gets 20.
#                        All 12 draw on the Mini's one plan allowance: when
#                        it runs out a chunk reads nothing and the job stops
#                        with a [gap], and the next night goes on.
#     CA_SB_IMPORT=PATH  first store readings scored on ANOTHER machine
#                        against a copy of this store (11 November 2026: the
#                        Air read the backlog beside the Mini; Chris, "merge
#                        over"): a SQLite file with a `stance` table, read by
#                        tools/ca_stance.py --import-rows, which takes only
#                        readings this store still lacks. Then the job goes
#                        on as usual: it reads what is left, rebuilds the
#                        sheets and publishes. CA_SB_CHUNK=0 imports only.
#
# WHY. Canada's recorded divisions on our ground are few, so most members'
# direction is in their own words. The stance pass (tools/ca_stance.py)
# places a member only where no signed vote or sponsorship reading does,
# labelled [SPEECH READING], one reading per area for an item on several
# (9 November 2026: a speech on sex-selective abortion had placed Kelly Block
# on the surrogacy sheet). The readings are signed off automatically by
# Chris's instruction (tools/ca_5ca.READ_LABEL).
#
# TIME. The Mini's lock makes every other job wait behind this one, and a
# waiter gives up after LOCK_WAIT (2 hours): so the run is short (90
# minutes) and stops asking for chunks when collector_budget.sh says the
# 5CA rebuild and the store's publish need the rest. Each chunk is stored as
# it is read, so a run cut short loses at most one chunk.
#
# FREE ONLY: the free session judge (Claude Code on the Mini's plan
# allowance, tools/session_judge.sh, which removes any API key). Then the
# federal 5CA sheets are rebuilt (tools/ca_5ca.py --all, offline), and the
# store is published. Its own heartbeat (tools/coverage.py ON_DEMAND).
#
# mini_run: score-outside-lock
# (14 November 2026, tools/judge_stage.py): on the Mini the scoring runs in
# the judge's own clone against a copy of the store, outside the writers'
# lock; then, under the lock, JUDGE_PHASE=save applies the staged queues and
# the rest of this script runs as before. Unset (GitHub, by hand): one pass.
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Canada stance backfill}"
export PYTHONUNBUFFERED=1

if [ -n "${CA_SB_ONLY:-}" ]; then
  PICK=(--only "$CA_SB_ONLY")
else
  PICK=(--sitting-first)
fi
CHUNK="${CA_SB_CHUNK:-240}"
export JUDGE_WORKERS="${JUDGE_WORKERS:-12}"
PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import uk_stance_judge as s; print(s.STANCE_PROMPT)')"
rc=0
if [ -n "${CA_SB_IMPORT:-}" ]; then
  python3 tools/ca_stance.py --import-rows "$CA_SB_IMPORT" || { echo "  [gap] ca-stance: the import failed"; rc=1; }
fi
if [ "${JUDGE_PHASE:-}" = save ]; then
  # The save phase (mini_run.sh step 0b): the readings scored outside the
  # lock go into the store, then the sheets and the publish below. With no
  # import and nothing staged there is nothing to publish.
  python3 tools/judge_stage.py apply
  jrc=$?
  if [ "$jrc" -eq 4 ]; then
    [ -z "${CA_SB_IMPORT:-}" ] && exit "$rc"
  elif [ "$jrc" -ne 0 ]; then
    rc=1
  fi
  CHUNK=0; SP_SKIP=1
fi
python3 tools/ca_stance.py "${PICK[@]}" || rc=1
while [ "$CHUNK" -gt 0 ]; do
  left="$(bash tools/collector_budget.sh 100000 "$SECONDS")"
  # A chunk takes 10 to 15 minutes, its sessions side by side (7 November
  # 2026: 344 items in 70 minutes on one session).
  if [ "$left" -lt 1200 ]; then
    echo "  ca-stance: time budget spent; the next run goes on"
    break
  fi
  before="$(python3 tools/ca_stance.py "${PICK[@]}" | sed -n 's/^ca-stance: \([0-9]*\) unscored.*/\1/p')"
  [ "${before:-0}" -eq 0 ] && { echo "  ca-stance: nothing left to read"; break; }
  SESSION_JUDGE_PROMPT="$PROMPT" \
    bash tools/session_judge.sh tools/ca_stance.py "$CHUNK" 20 "${PICK[@]}" || { rc=1; break; }
  after="$(python3 tools/ca_stance.py "${PICK[@]}" | sed -n 's/^ca-stance: \([0-9]*\) unscored.*/\1/p')"
  if [ "${after:-0}" -ge "${before:-0}" ]; then
    echo "  [gap] ca-stance: a chunk read nothing (is claude signed in?); stopping"
    rc=1
    break
  fi
done
# THE OTHER EDITIONS (13 November 2026, thread "Find gaps no thread covers
# yet"). Canada's backlog was cleared on 11 November, so most nights this job
# now reads a handful of items and stops. The stance pass for the other
# twenty editions (tools/stance_pass.py: US, Ireland, Australia, the EU, the
# European and Latin American editions) was capped at STANCE_PASS_MAX (100)
# a WEEK in the Sunday editions-session-judge, and its backlog grew from
# 4,870 items (23 October) to 9,393 (store of 13 November, 17:43): at 100 a
# week, 94 weeks. Chris (9 November): "scoring of all speeches should be
# automated". So the rest of this job's 90 minutes goes to the same pass,
# same free judge, same prompt, in its own fair order (whole speeches, then
# passages, then questions, the countries in turn, newest first). Its
# readings are AUTOMATIC and place a member only where no signed reading
# does, labelled [SPEECH READING], from each country's next weekly sheets.
# STANCE_SB=0 turns this phase off; STANCE_SB_CHUNK sets its chunk.
# STANCE_SB_MAX=N (14 November 2026; Chris, "Start running half the backlog
# now"): stop once N items have been read in this run (a one-off pass over
# part of the backlog). Unset: no cap but the time budget. The count goes on
# across the yield chain's re-queues (STANCE_SB_DONE carries it, as
# mini_run.sh re-queues a yielded backfill with the same environment).
SP_CHUNK="${STANCE_SB_CHUNK:-240}"
[ "${STANCE_SB:-1}" = 0 ] && SP_CHUNK=0
[ -n "${SP_SKIP:-}" ] && SP_CHUNK=0
SP_MAX="${STANCE_SB_MAX:-0}"
SP_DONE_FILE="${STANCE_SB_DONE:-}"
sp_done=0
[ -n "$SP_DONE_FILE" ] && [ -f "$SP_DONE_FILE" ] && sp_done="$(cat "$SP_DONE_FILE" 2>/dev/null || echo 0)"
sp_left() { python3 tools/stance_pass.py --pending | sed -n 's/^ *total queueable: \([0-9]*\).*/\1/p'; }
while [ "$rc" -eq 0 ] && [ "$SP_CHUNK" -gt 0 ]; do
  left="$(bash tools/collector_budget.sh 100000 "$SECONDS")"
  if [ "$left" -lt 1200 ]; then
    echo "  stance-pass: time budget spent; the next run goes on"
    break
  fi
  if [ "${JUDGE_PHASE:-}" != score ] && python3 tools/mini_yield.py; then
    echo "  stance-pass: another job is waiting; the next run goes on"
    break
  fi
  this_chunk="$SP_CHUNK"
  if [ "$SP_MAX" -gt 0 ]; then
    if [ "$sp_done" -ge "$SP_MAX" ]; then
      echo "  stance-pass: STANCE_SB_MAX ($SP_MAX) read; stopping"
      break
    fi
    [ $((SP_MAX - sp_done)) -lt "$this_chunk" ] && this_chunk=$((SP_MAX - sp_done))
  fi
  before="$(sp_left)"
  [ "${before:-0}" -eq 0 ] && { echo "  stance-pass: nothing left to read"; break; }
  SESSION_JUDGE_PROMPT="$PROMPT" \
    bash tools/session_judge.sh tools/stance_pass.py "$this_chunk" 20 || { rc=1; break; }
  after="$(sp_left)"
  if [ "${after:-0}" -ge "${before:-0}" ]; then
    echo "  [gap] stance-pass: a chunk read nothing (is claude signed in?); stopping"
    rc=1
    break
  fi
  sp_done=$((sp_done + before - after))
  [ -n "$SP_DONE_FILE" ] && echo "$sp_done" > "$SP_DONE_FILE"
  echo "  stance-pass: $((before - after)) read this chunk, $after left${SP_MAX:+ ($sp_done of ${SP_MAX} this pass)}"
done

# The score phase's store is a copy: its readings are staged, and the save
# phase rebuilds the sheets and publishes.
[ "${JUDGE_PHASE:-}" = score ] && exit $rc

python3 tools/ca_5ca.py --all || { echo "  [gap] the 5CA sheets failed; last week's stand"; rc=1; }

python3 tools/db_state.py --push || rc=1
exit $rc
