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
WEEK=$(TZ=Europe/London python3 -c "import datetime; t=datetime.date.today(); print((t + datetime.timedelta(days=1) if t.weekday() == 6 else t - datetime.timedelta(days=t.weekday())).isoformat())")
echo "Pulling for week commencing $WEEK"
TRIAGE=auto python3 run_weekly.py --pull "$WEEK" || rc=1
python3 tools/backfill_pq_text.py --limit 400 || rc=1
python3 tools/pull_pq_awaiting.py || rc=1        # questions still awaiting an answer (24 Oct 2026)
python3 tools/pull_seat_results.py || rc=1       # seat results history for the constituency pages (25 Oct 2026)
python3 tools/pull_calls_for_evidence.py || rc=1 # select committees' calls for evidence for the consultations page (26 Oct 2026)
python3 tools/pull_edms.py || rc=1               # early day motions on our issues and who signed them (26 Oct 2026)
python3 tools/pull_ministers.py || rc=1          # ministers, responsibilities, who answered our questions (26 Oct 2026)
python3 tools/pull_bill_stages.py || rc=1       # every board bill's stages for the Bills section (26 Oct 2026)
python3 tools/pull_sis.py || rc=1               # SIs on our issues or under a board Act (26 Oct 2026)
python3 tools/pull_statements.py || rc=1         # statements to Parliament for the statements archive (26 Oct 2026)
python3 tools/pull_judgments.py || rc=1          # Supreme Court cases on our issues for the courts page (26 Oct 2026)
python3 tools/pull_committees.py --detail-minutes 30 || rc=1         # Westminster committee business, sessions, publications (26 Oct 2026)
python3 tools/pull_councils.py || rc=1           # councils, councillors and local results (25 Oct 2026)
python3 tools/pull_elections.py || rc=1          # elections to come and council by-elections (26 Oct 2026)
python3 tools/pull_pbc_attendance.py || rc=1
python3 tools/load_appgs.py || rc=1
python3 tools/pull_interests.py || rc=1
python3 tools/pull_division_rolls.py || rc=1
# The UK edition's civic layer (16 October 2026): e-petitions and GOV.UK
# consultations/publications on our ground. Each exits 1 on any gap and
# writes the gap lines for Monday's footer.
python3 tools/uk_petitions.py || rc=1
python3 tools/govuk_docs.py || rc=1
# Official statistics release calendars (GOV.UK, PHS, NRS) on our topics
# (22 October 2026; config/stats_watch.yaml).
python3 tools/stats_watch.py || rc=1

# The archive before the store: a store citing payloads the archive lacks is
# the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
