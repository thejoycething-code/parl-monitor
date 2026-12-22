#!/bin/bash
# Sunday pull on the Mac Mini (tools/mini_run.sh sunday-pull, Sundays 02:00
# London): pull every feed for the coming week, write the review file, then
# publish the raw archive and the store. TRIAGE=auto no longer spends: since
# 16 October 2026 the items are left for the free session judge
# (jobs/uk-session-judge.sh, Sundays 12:30) and the paid API judge and stance
# pass run only with UK_PAID_JUDGE=1. GitHub's .github/workflows/sunday-pull.yml is the backup and
# skips itself when this has run (mini-check, cover-hours).
#
# THE SAME STEPS AS THE WORKFLOW, IN ITS ORDER (tests/test_mini_jobs.py holds
# the two together; folding them into one script is for after a few clean
# Sundays). As there, the follow-up steps run whatever the pull did, and
# whatever was gathered is published. run_weekly.py's pull_log makes a second
# pull for the same week a no-op.
#
# mini_run: commit reviews
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Sunday pull}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
# EVERY STEP WITHIN THE TIME, THEN PUBLISH (12 November 2026). On 1 and 8
# November the job reached mini_run's JOB_TIMEOUT (5400s) inside the 26
# October additions (statements, Supreme Court, committees) and was killed
# before db_state.py --push, so nothing it gathered was published for 18
# days, and every weekday deploy fetched the same tables again with
# --if-empty (25 to 45 minutes a deploy). Now each step runs with what is
# left before DEADLINE, PUBLISH_SECONDS short of the job's limit; a step
# that cannot finish is stopped (its store writes so far stand), the rest
# wait for next Sunday with a [gap] line, and the publish below always runs.
PUBLISH_SECONDS=900
DEADLINE=$(( ${JOB_TIMEOUT:-5400} - PUBLISH_SECONDS ))
step() {
  local left=$(( DEADLINE - SECONDS ))
  if [ "$left" -le 60 ]; then
    echo "  [gap] out of time, left for next Sunday: $*"
    rc=1
    return
  fi
  perl tools/timelimit.pl "$left" "$@"
  local got=$?
  if [ "$got" -eq 142 ]; then
    echo "  [gap] stopped at the deadline (what it stored stands): $*"
    rc=1
  elif [ "$got" -ne 0 ]; then
    rc=1
  fi
}
WEEK=$(TZ=Europe/London python3 -c "import datetime; t=datetime.date.today(); print((t + datetime.timedelta(days=1) if t.weekday() == 6 else t - datetime.timedelta(days=t.weekday())).isoformat())")
echo "Pulling for week commencing $WEEK"
step env TRIAGE=auto python3 run_weekly.py --pull "$WEEK"
step python3 tools/backfill_pq_text.py --limit 400
step python3 tools/pull_pq_awaiting.py # questions still awaiting an answer (24 Oct 2026)
step python3 tools/pull_seat_results.py # seat results history for the constituency pages (25 Oct 2026)
step python3 tools/pull_calls_for_evidence.py # select committees' calls for evidence for the consultations page (26 Oct 2026)
step python3 tools/pull_edms.py # early day motions on our issues and who signed them (26 Oct 2026)
step python3 tools/pull_ministers.py # ministers, responsibilities, who answered our questions (26 Oct 2026)
step python3 tools/pull_bill_stages.py # every board bill's stages for the Bills section (26 Oct 2026)
step python3 tools/pull_sis.py # SIs on our issues or under a board Act (26 Oct 2026)
step python3 tools/pull_statements.py # statements to Parliament for the statements archive (26 Oct 2026)
step python3 tools/pull_judgments.py # Supreme Court cases on our issues for the courts page (26 Oct 2026)
step python3 tools/pull_judgments.py --court jcpc --years "$(( $(date +%Y) - 1 ))-$(date +%Y)" # Privy Council cases, this year and last (22 Dec 2026)
step python3 tools/pull_committees.py --detail-minutes 15 # Westminster committee business, sessions, publications (26 Oct 2026)
step python3 tools/pull_councils.py # councils, councillors and local results (25 Oct 2026)
step python3 tools/pull_elections.py # elections to come and council by-elections (26 Oct 2026)
step python3 tools/pull_pbc_attendance.py
step python3 tools/load_appgs.py
step python3 tools/pull_interests.py
step python3 tools/pull_division_rolls.py
# The UK edition's civic layer (16 October 2026): e-petitions and GOV.UK
# consultations/publications on our ground. Each exits 1 on any gap and
# writes the gap lines for Monday's footer.
step python3 tools/uk_petitions.py
step python3 tools/govuk_docs.py
step python3 tools/ministers_meetings.py
step python3 tools/pull_ec_donations.py
step python3 tools/dg_consultations.py --nation nhse # NHS England's consultation hub: draft service specifications (G5, 22 Nov 2026)
# Official statistics release calendars (GOV.UK, PHS, NRS) on our topics
# (22 October 2026; config/stats_watch.yaml).
step python3 tools/stats_watch.py
step python3 tools/la_pull.py --gaps-ok # London Assembly: Members, Plenary votes, questions to the Mayor (13 Dec 2026)
step python3 tools/uk_courts.py --gaps-ok # Scottish and NI court rulings (14 Dec 2026)
step python3 tools/uk_tribunals.py --gaps-ok # employment tribunal and EAT decisions from GOV.UK (22 Dec 2026)
step python3 tools/ni_tribunals.py --gaps-ok # NI Industrial and Fair Employment Tribunal decisions (22 Dec 2026)
step python3 tools/uk_tra.py --gaps-ok # teacher misconduct panel outcomes from GOV.UK (22 Dec 2026)
# Held until The National Archives grants the computational analysis licence
# (22 Dec 2026): FCL_LICENSED=1 in ~/runner/settings switches these on.
if [ "${FCL_LICENSED:-0}" = 1 ]; then
  step python3 tools/uk_pfd.py --gaps-ok # coroners' prevention of future deaths reports
  step python3 tools/uk_judiciary.py --gaps-ok # judgments published on judiciary.uk
fi
step python3 tools/fcl_takedown.py --gaps-ok # judgments Find Case Law took down leave the site (22 Dec 2026)
step python3 tools/backfill_debates_twfy.py --days 21 # Westminster speeches the term search misses, from the Hansard scrape (15 Dec 2026)
step python3 tools/uk_oral_evidence.py --days 21 --gaps-ok # select committee questioning, from the Committees API transcripts (16 Dec 2026)

# The archive before the store: a store citing payloads the archive lacks is
# the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
