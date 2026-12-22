#!/bin/bash
# A second reading of the judge's stored YES/NO vote verdicts, on the Mac
# Mini, by hand (src/verdict_recheck.py, tools/verdict_recheck.py; 22
# December 2026, after the Opus 5.6 pilot on 276 votes).
#
#     JOB_TIMEOUT=21600 ~/runner/parl-monitor/tools/mini_run.sh verdict-recheck
#
# Pass 1, FIRST READING: RECHECK_FIRST_MAX items (default 2000) by
# RECHECK_FIRST_MODEL (default haiku, which resolves to claude-haiku-5-5),
# 25 to a session, RECHECK_WORKERS at once (default 4). An answer that
# matches the stored side confirms it; any other marks the vote disputed.
# Pass 2, REFEREE: RECHECK_REFEREE_MAX disputed items (default 600) by
# RECHECK_REFEREE_MODEL (default claude-opus-5-6); its answer replaces the
# stored verdict (still AUTOMATIC; a signed reading always wins), and the old
# one stays in vote_verdicts_recheck: `python3 tools/verdict_recheck.py
# --undo` puts every replaced verdict back. Run it again until --status says
# nothing waits. Plan allowance only: tools/session_judge.sh strips any API
# key. Heartbeat "Vote verdicts recheck" (tools/coverage.py ON_DEMAND).
#
# mini_run: score-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Vote verdicts recheck}"
export PYTHONUNBUFFERED=1

rc=0
python3 tools/vote_verdicts.py --rules || { echo "  [gap] the vote-verdict rules failed for a country"; rc=1; }
if [ "${JUDGE_PHASE:-}" = save ]; then
  python3 tools/judge_stage.py apply
  jrc=$?
  [ "$jrc" -eq 4 ] && exit 0
  [ "$jrc" -eq 0 ] || rc=1
else
  export SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "."); from src import vote_verdicts; print(vote_verdicts.VERDICT_PROMPT)')"
  export JUDGE_WORKERS="${RECHECK_WORKERS:-4}"
  M1="${RECHECK_FIRST_MODEL:-haiku}"
  CLAUDE_MODEL="$M1" bash tools/session_judge.sh tools/verdict_recheck.py \
    "${RECHECK_FIRST_MAX:-2000}" 25 --model "$M1"
  jrc=$?
  [ "$jrc" -eq 3 ] && exit 0
  [ "$jrc" -eq 0 ] || rc=1
  M2="${RECHECK_REFEREE_MODEL:-claude-opus-5-6}"
  CLAUDE_MODEL="$M2" bash tools/session_judge.sh tools/verdict_recheck.py \
    "${RECHECK_REFEREE_MAX:-600}" 25 --referee --model "$M2"
  jrc=$?
  [ "$jrc" -eq 0 ] || [ "$jrc" -eq 3 ] || rc=1
  python3 tools/verdict_recheck.py --status
  [ "${JUDGE_PHASE:-}" = score ] && exit $rc
fi
python3 tools/verdict_recheck.py --status
python3 tools/db_state.py --push || exit 1
exit $rc
