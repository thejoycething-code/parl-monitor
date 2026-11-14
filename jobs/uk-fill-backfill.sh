#!/bin/bash
# The UK tables the Sunday pull has not filled yet, BY HAND on the Mac Mini
# (12 November 2026, Chris: "Build 4"). The deploy used to fetch them with
# --if-empty every weekday (27 of its 42 minutes on 12 November) and never
# kept them; it no longer does (jobs/deploy-tracker.sh uk_pull). The hand
# Sunday pull of 12 November ran out of time before these, so this runs the
# Sunday pull's later steps once, each --if-empty where the tool has it, and
# publishes. A backfill by name, so it yields the lock to any other job
# (tools/mini_run.sh step 2b) and is queued again behind it.
#
#   cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     uk-fill-backfill >> ~/runner/logs/uk-fill-backfill.log 2>&1 &
#
# Statements read from 1 July 2024 (the tool's start when empty): on 12
# November the hand Sunday pull stopped inside them with 75 stored, and the
# tool's default (newest stored less three weeks) would never go back.
#
# Re-running it is safe: a filled table is skipped (--if-empty), and the
# weekly feeds below read only what is new.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the Sunday pull's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK fill backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
PUBLISH_SECONDS=900
DEADLINE=$(( ${JOB_TIMEOUT:-3600} - PUBLISH_SECONDS ))
step() {
  if python3 tools/mini_yield.py; then
    echo "  [gap] yielded the lock before: $*; the rest on the next run"
    YIELDED=1
    return
  fi
  local left=$(( DEADLINE - SECONDS ))
  if [ "$left" -le 60 ]; then
    echo "  [gap] out of time, left for the next run: $*"
    return
  fi
  perl tools/timelimit.pl "$left" "$@"
  local got=$?
  if [ "$got" -eq 142 ]; then
    echo "  [gap] stopped at the deadline (what it stored stands): $*"
  elif [ "$got" -ne 0 ]; then
    echo "  [gap] exit $got: $*"
  fi
}
YIELDED=
for s in \
  "python3 tools/pull_judgments.py --if-empty" \
  "python3 tools/pull_committees.py --if-empty" \
  "python3 tools/pull_councils.py --if-empty" \
  "python3 tools/pull_elections.py --if-empty" \
  "python3 tools/pull_sis.py" \
  "python3 tools/pull_statements.py --since 2024-07-01" \
  "python3 tools/pull_pbc_attendance.py" \
  "python3 tools/load_appgs.py" \
  "python3 tools/pull_interests.py" \
  "python3 tools/pull_division_rolls.py" \
  "python3 tools/uk_petitions.py" \
  "python3 tools/govuk_docs.py" \
  "python3 tools/stats_watch.py"; do
  [ -n "$YIELDED" ] && break
  # shellcheck disable=SC2086
  step $s
done
# A step's gaps are [gap] lines, not a failure: what it stored stands and the
# Sunday pull reads the same feeds every week. Only the publish can fail it.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
