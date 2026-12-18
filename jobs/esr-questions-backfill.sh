#!/bin/bash
# Spain's regional parliaments' questions on our ground (tools/esr_questions.py), BY HAND on
# the Mac Mini (11 December 2026): every list page of
# the current legislatures, item pages only for questions on our ground. About two hours.
# The Spain weekly reads what is new every week after this (jobs/es-weekly.sh).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh esr-questions-backfill \
#     >> ~/runner/logs/esr-questions-backfill.log 2>&1 &
#
# ESRQ_ONLY="ct,an,cm,as,cl" reads only those regions. The regions share one
# three-hour clock, in READERS' order: on 11 December 2026 it ran out in Castilla
# y Leon, and the three after it were never asked.
#
# ESRQ_CT_FROM="314:120,310" (13 December 2026), with ESRQ_ONLY=ct: only those
# Catalan types, each from that page of 50. The site took a minute and a half a
# page that day, 200 pages of written questions: too many for one run's clock.
#
# The raw archive, then the store.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain regional questions backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/esr_questions.py --pages "${ESRQ_PAGES:-1500}" --max-items 3000 --budget-seconds 10800 ${ESRQ_ONLY:+--only "$ESRQ_ONLY"} ${ESRQ_CT_FROM:+--ct-from "$ESRQ_CT_FROM"}
case $? in
  0) ;;
  3) echo "  [gap] some question lists or items were not read or are left (lines above); run it again. Not a failure." ;;
  *) rc=1 ;;
esac
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
