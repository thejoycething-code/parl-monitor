#!/bin/bash
# Germany weekly on the Mac Mini (tools/mini_run.sh de-weekly, Sundays 20:00 London).
#     DE_RECLASSIFY=true    re-derive stored roll calls' areas and re-gate their
#                           amendment text first (one-off, after a taxonomy or gate change)
# .github/workflows/de-weekly.yml is the backup and skips itself when this has run
# (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW'S SCHEDULED RUN, IN ITS ORDER
# (tests/test_mini_jobs.py holds the two together). As there, the steps stop at the first failure. The judge evaluation runs whatever
# happened, as there.
# Whatever was gathered is published, as the workflow's guarded publish
# steps do.
# Triage and stance no longer spend (paid AI off, 16 October 2026): without
# DE_TRIAGE_PAID=1 / DE_STANCE_PAID=1 they leave their rows to the free
# session judge (jobs/europe-session-judge.sh, Mondays 14:30). The edition is DMed.
#
# mini_run: commit editions reviews docs/judge-eval.md profiles
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Germany weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

# DE_RECLASSIFY=true (20 October 2026): re-derive every stored roll call's
# areas offline (tools/de_rollcalls.py --reclassify), then re-gate every read
# Drucksache text against them (tools/amendment_text.py --limit 0, from the
# cache), in that order: the per-area gate (#230) reads the vote's own areas,
# so the NIPT polls 6727/6715 come out right only after the reclassify.
if [ "${DE_RECLASSIFY:-}" = "true" ]; then
  python3 tools/de_rollcalls.py --reclassify || exit 1
  python3 tools/amendment_text.py --cc de --limit 0 || [ $? -eq 3 ] || exit 1
fi

rc=0
(
  set -e
  python3 tools/de_rollcalls.py --all
  python3 tools/de_documents.py --mode terms
  python3 tools/de_agenda.py
  python3 tools/de_speeches.py
  python3 tools/de_petitions.py
  # Decided petitions (29 October 2026, tools/de_petition_decisions.py): the
  # Petitionsausschuss's Sammelübersichten from DIP, new and changed ones, and
  # the plenary's vote on each, for the petitions page. The first backfill
  # (338 of WP 21) took 15-16 minutes on the Mini; at most ten here,
  # the rest on later runs. Exit 3 (gaps recorded) is not a failure.
  python3 tools/de_petition_decisions.py --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" || [ $? -eq 3 ]
  python3 tools/de_courts.py
  # The Constitutional Court's published decisions (22 December 2026,
  # src/court_sources/de.py): the federal open data's table of contents, new
  # BVerfG decisions only.
  python3 tools/country_courts.py de --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || echo "  [gap] de-courts recorded gaps or failed; the next run retries"
  python3 tools/de_amendments.py
  # What a roll call is ON (16 October 2026, tools/amendment_text.py, src/amendtext_de.py):
  # the Drucksache's DIP text; exit 3 (gaps recorded) is not a failure.
  python3 tools/amendment_text.py --cc de --budget-seconds 300 || [ $? -eq 3 ]
  # The government's answers to the questions on our ground (19 October 2026,
  # tools/pq_answers.py, src/pq_answers_de.py): the Antwort Drucksache's DIP text;
  # newest first within five minutes, the rest next week; exit 3 is gaps recorded.
  python3 tools/pq_answers.py --cc de --budget-seconds 300 || [ $? -eq 3 ]
  python3 tools/de_committees.py
  python3 tools/de_profiles.py
  python3 tools/de_triage.py
  python3 tools/de_stance.py --limit 200
  python3 tools/de_briefs.py
  # The old issue pages (tools/de_issues.py, /de-issues.html) were retired on
  # 20 October 2026: /de/issues.html (src/country_pages.py, built with the site)
  # carries everything they showed, and partner_site/vercel.json redirects the
  # old addresses to it.
  # Government consultations and publications (tools/gov_docs_step.sh,
  # tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
  # country's government consultations and publications on our ground into
  # gov_docs, before the edition, so the countdown's deadline rows are this
  # week's. Never fatal: a source that failed is a [gap] line and a gaps row.
  bash tools/gov_docs_step.sh de
  # Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
  # 19 October 2026): regulations on our ground and their stages, after
  # gov docs (which it mirrors), so comment and disallowance deadlines are
  # this week's countdown rows. Never fatal.
  bash tools/secondary_leg_step.sh de
  # The shared agenda (tools/country_agenda.py, src/agendas/de.py): the
  # plenary Tagesordnung dated by its sitting days and the committees'
  # sittings, read BEFORE the edition since its countdown layout (16 October
  # 2026) builds the sitting-days line and the tables from it. A failure is a
  # [gap]; the edition renders from the last run.
  python3 tools/country_agenda.py de \
    || echo "  [gap] the shared agenda step failed for de"
  python3 tools/de_monitor.py --edition --dm
) || rc=1

# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the sixteen Landtage' upcoming plenary and committee agendas into regional_agenda,
# for the countdown. At most five minutes; a region not read is a [gap] line
# and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh de "$SECONDS"

# The 5CA sheets (tools/de_5ca.py, data/5ca/de-5ca-bundestag-*.csv): offline,
# from the store as it stands, seconds to run. The vote page
# (partner_site/de-votes.html) is no longer built here (23 October 2026: Chris, 'Move them onto the shared template'):
# tools/make_country_votes.py writes it on the shared template at every deploy
# and in the Sunday editions-session-judge job. They run whatever the collectors did. Only SIGNED
# readings in config/de_stance.yaml place anyone or colour a vote. A failure is
# a gap, never a lost week: last week's sheets and page stand.
python3 tools/de_5ca.py --all \
  || echo "  [gap] de-5ca: the 5CA sheets failed; last week's stand"

# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /de/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py de --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] de-ministers recorded gaps or failed; the Ministers page shows the last read"
# THE SHARED COUNTRY FRAMEWORKS (16 October 2026, branch de-ca-gaps), read
# through the reader adapter src/editions/de.py; each failure is a [gap]
# line, never the run's, and none of them touches the German edition above.
# The shared agenda (tools/country_agenda.py de) now runs before the edition,
# above; the daily sweep and the profiles read the same run.
# Member intelligence (tools/member_intel.py, src/member_intel.fetch_de):
# every Bundestag committee's members from the Bundestag's own committee
# pages (about 80 requests, robots.txt asked); last week's rows stand on a
# failure. Since 19 October 2026 also the Nebentätigkeiten from
# abgeordnetenwatch's API (written permission, #229; 2.5 s apart, #196; a few
# requests); DE_SIDEJOBS=0 switches them off.
python3 tools/member_intel.py de \
  || echo "  [gap] member-intel: de not fully read; last week's rows kept"
# Member profiles (tools/member_profiles.py): profiles/de/, this term's
# Bundestag members, their recorded positions on our ground and their seats.
python3 tools/member_profiles.py de \
  || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# the Bundestag's watched and tier-1 recorded votes not briefed yet (the
# daily job, jobs/vote-briefs-daily.sh, briefs most of them the day they
# are taken), one DM to Chris alone, de-duplicated in data/vote-briefs/de.json.
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
python3 tools/country_vote_briefs.py --country de --send \
  || echo "  [gap] vote briefs failed for de; the next run retries"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, after the edition, from the store as it stands; sends nothing, no
# social clips. A failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc de \
  || echo "  [gap] debate packs failed for de; last week's packs stand"
# Results by Wahlkreis (tools/pull_de_seat_results.py, 29 October 2026) for the
# Constituencies page and its Wahlkreis pages (src/de_constituencies.py): the
# Bundeswahlleiterin's files (btw_kerg.zip, every election 1949-2021; the 2025
# kerg2.csv and members file), 2.5 s apart, robots.txt asked at run time. Each
# election is read once; once all are read a run asks nothing and only
# re-stamps de_seat_events. A refused or unreadable file is a [gap] that keeps
# what is stored (exit 3); never the run's.
r=0
python3 tools/pull_de_seat_results.py || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] de-seat-results exited $r; the Constituencies pages show the last read"
fi

WEEK=$(TZ=Europe/London python3 -c "import datetime; t=datetime.date.today(); print((t - datetime.timedelta(days=t.weekday())).isoformat())")
echo "German judge evaluation for week commencing $WEEK"
python3 tools/de_judge_eval.py ingest || rc=1
python3 tools/de_judge_eval.py sample --week "$WEEK" || rc=1
python3 tools/de_judge_eval.py report --write || rc=1

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
