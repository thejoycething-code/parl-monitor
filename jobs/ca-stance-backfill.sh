#!/bin/bash
# Canada: read sitting members' and senators' own speeches and written
# questions on the issues whose 5CA sheets place nobody, BY HAND on the Mac
# Mini, repeatedly until done (7 November 2026: Chris, "ship Canada"). Not a
# feed and not scheduled (no plist, no workflow).
#
#   cd ~ && JOB_TIMEOUT=19800 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ca-stance-backfill >> ~/runner/logs/ca-stance-backfill.log 2>&1 &
#
#     CA_SB_ONLY="commons:3,9,10;senate:1,3,4,6,9,10,12"
#                        which sheets to fill, as tools/ca_stance.py --only
#                        (the default: the sheets that placed nobody on 7
#                        November 2026, House gender medicine, marriage and
#                        family, surrogacy; the Senate's abortion, gender
#                        medicine, conversion practices, parental rights,
#                        marriage and family, surrogacy, prostitution)
#     CA_SB_MAX=400      items offered this run (sessions of 20)
#     JUDGE_WORKERS=N    sessions at once (tools/session_judge.sh)
#
# WHY. Canada has no recorded division on those issues in those chambers
# since 2010 (one Senate vote, C-16, is not our ground), so no signed reading
# can place anyone and every row is 0. The members' own words can: the stance
# pass (tools/ca_stance.py, 22 October 2026: "let speech readings place
# members like Germany") places a member only where no signed reading does,
# labelled [SPEECH READING]. The Sunday judge reads 40 a week, newest first,
# so the 2010-2026 backlog is never reached that way, by design; this job
# reads the part of it that fills an empty sheet: sitting members only, on
# those areas only.
#
# FREE ONLY: the free session judge (Claude Code on the Mini's plan
# allowance, tools/session_judge.sh, which removes any API key). Then the
# federal 5CA sheets are rebuilt (tools/ca_5ca.py --all, offline), and the
# store is published. Its own heartbeat (tools/coverage.py ON_DEMAND).
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Canada stance backfill}"
export PYTHONUNBUFFERED=1

ONLY="${CA_SB_ONLY:-commons:3,9,10;senate:1,3,4,6,9,10,12}"
rc=0
python3 tools/ca_stance.py --only "$ONLY" || rc=1
SESSION_JUDGE_PROMPT="$(python3 -c 'import sys; sys.path.insert(0, "tools"); import uk_stance_judge as s; print(s.STANCE_PROMPT)')" \
  bash tools/session_judge.sh tools/ca_stance.py "${CA_SB_MAX:-400}" 20 --only "$ONLY" || rc=1
python3 tools/ca_stance.py --only "$ONLY" || rc=1
python3 tools/ca_5ca.py --all || { echo "  [gap] the 5CA sheets failed; last week's stand"; rc=1; }

python3 tools/db_state.py --push || rc=1
exit $rc
