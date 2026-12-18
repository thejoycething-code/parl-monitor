#!/bin/bash
# UN member states, their envoys and delegations, and the envoys' careers
# (18 December 2026, thread "Close EU and UN data gaps"; Chris: "Sort out
# members, key representatives and delegations for the UN too"). Weekly,
# Sunday 03:30 London (ops/launchd/net.citizengo.parlmonitor.un-people.plist),
# so the Monday deploy shows the week's Blue Book. No GitHub workflow: the
# cloud cannot reach Wikidata. By hand, the archived Blue Book copies too:
#
#   UN_PEOPLE_WAYBACK=1 ~/runner/parl-monitor/tools/mini_run.sh un-people
#
# tools/un_people.py: the UN Protocol's Blue Book file (missions, diplomats,
# official phones and e-mails), Wikidata's UN envoys since 2010 and their
# offices held. Re-running is safe (upserts; nobody is deleted).
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c).
# mini_run: collect-outside-lock
# mini_run: lane-pool unpeople
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UN people weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
args=()
[ -n "${UN_PEOPLE_WAYBACK:-}" ] && args+=(--wayback)
python3 tools/un_people.py "${args[@]}"
case $? in
  0) ;;
  3) echo "  [gap] un-people recorded gaps (gaps table); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
