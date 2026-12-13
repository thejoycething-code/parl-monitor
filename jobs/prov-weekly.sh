#!/bin/bash
# Provinces weekly on the Mac Mini (tools/mini_run.sh prov-weekly, Wednesdays 11:00 London).
# .github/workflows/prov-weekly.yml is the backup and skips itself when this has run
# (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW'S SCHEDULED RUN, IN ITS ORDER
# (tests/test_mini_jobs.py holds the two together). As there, every step runs whatever the one before did.
# Whatever was gathered is published, as the workflow's guarded publish
# steps do.
# The dispatch-only backfills stay on GitHub, or run here by hand.
#
# THE JUDGE AND THE EDITION (9 October 2026). After the collectors:
# tools/prov_triage.py when the repository variable PROV_JUDGE is 'on'
# (Christopher's yes; read with gh when PROV_JUDGE is unset here; OFF), then
# the 5CA sheets, then the edition (tools/prov_monitor.py) and its DM to
# Christopher alone. SPEAKS ONCE A DAY, as jobs/us-weekly.sh does: an edition
# already committed for today means another run sent the DM, so it is
# rewritten, not resent. Nothing else here spends or posts.
#
# mini_run: commit editions profiles
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Provinces weekly}"
export PYTHONUNBUFFERED=1
# The DM goes to Christopher alone (9 October 2026). On the Mini the Slack
# token comes from ~/runner/env, as for the US and Irish weeklies.
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
python3 tools/raw_state.py --pull || exit 1

rc=0
# step: run one command; exit 3 is "gaps recorded" (prov_collect.py logs them
# under their feed and the coverage watch shows them), so it is not the run's
# failure. Any other non-zero still is. (29 November 2026: weekly runs on 18 and
# 25 November were reported FAILED after publishing, only for gap exit 3.)
step() {
  "$@"; local s=$?
  if [ "$s" -ne 0 ] && [ "$s" -ne 3 ]; then
    # Name the step: on 30 November the run was FAILED by a step nobody could find in the log.
    echo "  [step-failed] $*: exit $s"
    rc=1
  fi
  return 0
}
step python3 tools/prov_collect.py --prov ab --resume --budget-seconds 900
step python3 tools/prov_collect.py --prov sk --resume --budget-seconds 600
step python3 tools/prov_collect.py --prov bc --resume --budget-seconds 600
step python3 tools/prov_collect.py --prov mb --resume --budget-seconds 900
step python3 tools/prov_collect.py --prov on --resume --budget-seconds 900
step python3 tools/prov_collect.py --prov nb --resume --budget-seconds 1200
step python3 tools/prov_collect.py --prov nl --resume --budget-seconds 600
step python3 tools/prov_collect.py --prov ns --resume --budget-seconds 900
# Yukon (9 November 2026): the Assembly allowlisted the Mini's address only.
step python3 tools/prov_collect.py --prov yt --resume --budget-seconds 300
# Northwest Territories (10 November 2026): votes and members from the Hansard PDFs.
step python3 tools/prov_collect.py --prov nt --resume --budget-seconds 300
step python3 tools/prov_collect.py --prov nu --resume --budget-seconds 300
# Prince Edward Island (13 November 2026): listed Hansard days and the Order Paper.
step python3 tools/prov_collect.py --prov pe --resume --budget-seconds 300
step python3 tools/prov_collect.py --prov qc --roster-only --budget-seconds 600
step python3 tools/prov_collect.py --prov qc --resume --budget-seconds 900
step python3 tools/prov_speeches.py --prov ab --resume --budget-seconds 600
step python3 tools/prov_speeches.py --prov sk --resume --budget-seconds 600
step python3 tools/prov_speeches.py --prov bc --resume --budget-seconds 480
step python3 tools/prov_speeches.py --prov mb --resume --budget-seconds 600
step python3 tools/prov_speeches.py --prov on --resume --budget-seconds 600
step python3 tools/prov_speeches.py --prov nb --resume --budget-seconds 900
step python3 tools/prov_speeches.py --prov nl --resume --budget-seconds 480
step python3 tools/prov_speeches.py --prov ns --resume --budget-seconds 600
step python3 tools/prov_speeches.py --prov qc --resume --budget-seconds 600
step python3 tools/prov_speeches.py --prov yt --resume --budget-seconds 600
# Yukon from its broadcast captions when the Hansard can't be read (tools/caption_record.py, 13 Dec 2026)
step python3 tools/caption_record.py --cc ca-yt --budget-seconds 300
step python3 tools/prov_speeches.py --prov nt --resume --budget-seconds 300
step python3 tools/prov_speeches.py --prov nu --resume --budget-seconds 300
step python3 tools/prov_speeches.py --prov pe --resume --budget-seconds 300
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the provincial and territorial legislatures' upcoming plenary and committee agendas into regional_agenda,
# for the countdown. At most five minutes (order papers,
# calendars, committee notices); a region not read is a [gap] line
# and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh ca "$SECONDS"

# The judge, only on Christopher's yes (repository variable PROV_JUDGE = on).
# Its backlog on 9 October 2026 was 426 items, about $1.01 (--dry-run).
JUDGE="${PROV_JUDGE:-}"
if [ -z "$JUDGE" ] && [ -z "${GITHUB_ACTIONS:-}" ] && command -v gh >/dev/null 2>&1; then
  JUDGE=$(gh variable get PROV_JUDGE -R thejoycething-code/parl-monitor 2>/dev/null || true)
fi
if [ "$JUDGE" = "on" ]; then
  python3 tools/prov_triage.py --budget-seconds 1200 || rc=1
fi

step python3 tools/prov_5ca.py --prov ab --all
step python3 tools/prov_5ca.py --prov sk --all
step python3 tools/prov_5ca.py --prov bc --all
step python3 tools/prov_5ca.py --prov mb --all
step python3 tools/prov_5ca.py --prov on --all
step python3 tools/prov_5ca.py --prov nb --all
step python3 tools/prov_5ca.py --prov nl --all
step python3 tools/prov_5ca.py --prov ns --all
step python3 tools/prov_5ca.py --prov yt --all
step python3 tools/prov_5ca.py --prov nt --all
step python3 tools/prov_5ca.py --prov nu --all
step python3 tools/prov_5ca.py --prov pe --all
step python3 tools/prov_5ca.py --prov qc --all

# Member profiles (tools/prov_profiles.py, 10 November 2026): one per
# provincial member with a record on our ground, after the sheets whose
# placements they show; profiles/ca-prov/, committed. A failure is a gap,
# never the run's: the store is still published.
python3 tools/prov_profiles.py \
  || echo "  [gap] prov-profiles: the provincial profiles failed to render; the store is still published"

# The edition, after the sheets it quotes. Once a day.
TODAY=$(date +%Y-%m-%d)
if git ls-files --error-unmatch "editions/prov-monitor-$TODAY.md" >/dev/null 2>&1; then
  echo "edition for $TODAY already committed: rewriting it, not resending the DM"
  python3 tools/prov_monitor.py --edition || rc=1
else
  python3 tools/prov_monitor.py --edition --dm || rc=1
fi

# The archive before the store; both merge, never clobber.
step python3 tools/raw_state.py --push
step python3 tools/db_state.py --push
exit $rc
