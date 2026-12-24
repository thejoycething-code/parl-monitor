#!/bin/bash
# Universal Periodic Review recommendations on our ground, 2010 on (18 December
# 2026, thread "Close EU and UN data gaps"): which states told which to change
# its abortion, marriage, gender or speech laws, from the Working Group's report
# on each review (A/HRC/<session>/<n>; tools/un_upr.py). Re-running is safe (upserts).
#
#   cd ~ && JOB_TIMEOUT=21600 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     un-upr-backfill >> ~/runner/logs/un-upr-backfill.log 2>&1 &
#
#     UN_UPR_SESSIONS  Human Rights Council sessions (default 13-63: 2010 on;
#                      "none" skips the reports and only fills answers)
#
# Then the answers its addenda don't give, from UPR Info's database
# (tools/upr_info_answers.py, 24 December 2026).
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool undl
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UN UPR backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
if [ "${UN_UPR_SESSIONS:-}" != "none" ]; then
  python3 tools/un_upr.py --sessions "${UN_UPR_SESSIONS:-13-63}"
  case $? in
    0) ;;
    3) echo "  [gap] un-upr recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
    *) rc=1 ;;
  esac
fi
python3 tools/upr_info_answers.py
case $? in
  0) ;;
  3) echo "  [gap] some recommendations have no answer anywhere yet (gaps table). Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
