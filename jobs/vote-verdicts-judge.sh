#!/bin/bash
# The automatic vote verdicts' judge, DAILY on the Mac Mini
# (tools/mini_run.sh vote-verdicts-judge, every day 05:05 London;
# src/vote_verdicts.py, tools/vote_verdicts.py; 20 October 2026, branch
# `verdicts-faster`).
#
# WHY DAILY. Chris, 20 October 2026: the ~3,900 votes waiting for a verdict
# should be judged faster. At 150 a week inside the Sunday
# editions-session-judge they took six months; this job gives them a budget
# of their own every day, VOTE_VERDICTS_DAILY_MAX queue items (100 by
# default) in sessions of 25. A queue item is one vote or a GROUP of votes
# that are the same decision in substance (src/vote_verdicts.group_pending),
# so a day covers at least that many votes. The order: each country's
# current term first, then newer before older. The Sunday job keeps only the
# offline rules step; its judge step moved here (one budget, not two).
#
# THE FREE JUDGE: Claude Code on the Mini, signed in to Chris's claude.ai
# account, on the plan allowance, never the API (tools/session_judge.sh,
# which removes any API key from claude's environment). Every verdict is
# AUTOMATIC, not signed off; a signed reading always wins.
#
# MINI ONLY, NO GITHUB WORKFLOW: the CLI and the subscription live here. Its
# heartbeat is its own ("Vote verdicts judge", tools/coverage.py ON_DEMAND),
# and a failure DMs through mini_run.sh.
#
# Order: the rule verdicts first (offline, seconds: a reading confirmed or a
# direction set since yesterday is followed today, and what they decide is
# never offered to the judge), then the judge, then the store. When claude
# is missing or not signed in (exit 3), a [gap] line and a clean exit: the
# rules run again on Sunday, so nothing is published.
#
# mini_run: score-outside-lock
# (14 November 2026, tools/judge_stage.py): on the Mini the scoring runs in
# the judge's own clone against a copy of the store, outside the writers'
# lock; then, under the lock, JUDGE_PHASE=save applies the staged queues and
# the rest of this script runs as before. Unset (GitHub, by hand): one pass.
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Vote verdicts judge}"
export PYTHONUNBUFFERED=1

rc=0
python3 tools/vote_verdicts.py --rules || { echo "  [gap] the vote-verdict rules failed for a country"; rc=1; }
# The rules run in both phases: on the score phase's copy, so the judge is
# never offered what they decide; on the real store before the save.
if [ "${JUDGE_PHASE:-}" = save ]; then
  python3 tools/judge_stage.py apply
  jrc=$?
  # Exit 4: nothing scored since the last save. The rules above still ran on
  # the real store, so it is published all the same (24 December 2026: leaving
  # before the push failed the run as "changed the store but did not publish it").
  [ "$jrc" -eq 0 ] || [ "$jrc" -eq 4 ] || rc=1
else
  SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "."); from src import vote_verdicts; print(vote_verdicts.VERDICT_PROMPT)')" \
    bash tools/session_judge.sh tools/vote_verdicts.py "${VOTE_VERDICTS_DAILY_MAX:-100}" 25
  jrc=$?
  if [ "$jrc" -eq 3 ]; then
    exit 0                      # a gap, already logged; nothing to publish
  fi
  [ "$jrc" -eq 0 ] || rc=1
  [ "${JUDGE_PHASE:-}" = score ] && exit $rc  # a copy: the save phase applies what was staged
fi
python3 tools/vote_verdicts.py --pending | head -1
python3 tools/db_state.py --push || rc=1
exit $rc
