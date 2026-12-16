#!/bin/bash
# EU weekly on the Mac Mini (tools/mini_run.sh eu-weekly, Saturdays 11:00 London).
# .github/workflows/eu-weekly.yml is the backup and skips itself when this has run
# (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW'S SCHEDULED RUN, IN ITS ORDER
# (tests/test_mini_jobs.py holds the two together). As there, the steps stop at the first failure.
# Whatever was gathered is published, as the workflow's guarded publish
# steps do.
# Triage no longer spends (paid AI off, 16 October 2026): without
# EU_TRIAGE_PAID=1 it leaves its rows to the free session judge
# (jobs/europe-session-judge.sh, Mondays 14:30). The edition is DMed, with the
# secrets in config/secrets.yaml, as the workflow writes them.
#
# mini_run: commit editions partner_site docs briefs profiles
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
(
  set -e
  python3 tools/eu_dossiers.py
  python3 tools/eu_agenda.py
  python3 tools/eu_texts.py
  python3 tools/eu_rollcalls.py
  # What an amendment vote is ON (21 October 2026, tools/amendment_text.py,
  # src/amendtext_eu.py): the English text of the amendment a roll call
  # numbers, from the EP's open data; cached, re-applied every week after the
  # roll calls; exit 3 is gaps recorded (amendments with no English version yet).
  python3 tools/amendment_text.py --cc eu --budget-seconds 600 || [ $? -eq 3 ]
  python3 tools/eu_courts.py
  # Exit 3 is a gap recorded (the listing failed; 16 December 2026).
  python3 tools/eu_pqs.py || [ $? -eq 3 ]
  # The Commission's answers to the questions on our ground (19 October 2026,
  # tools/pq_answers.py, src/pq_answers_eu.py); exit 3 is gaps recorded.
  python3 tools/pq_answers.py --cc eu --budget-seconds 300 || [ $? -eq 3 ]
  python3 tools/eu_eci.py
  # eu_committees.py also reads every committee's agenda points from eMeeting
  # (20 October 2026, src/eu_cmte_agenda.py).
  python3 tools/eu_committees.py
  # Delegated acts and RPS measures with their objection periods (20 October
  # 2026, src/secondary_leg_sources/eu.py): never fatal, five minutes at most.
  bash tools/secondary_leg_step.sh eu
  python3 tools/eu_speeches.py
  python3 tools/eu_meps_enrich.py
  # Members' declared conflicts of interest (tools/member_intel.py eu,
  # src/member_registers.py, 21 October 2026): the EP Open Data API's
  # declarations of awareness of a conflict, into mi_interests. The
  # Declarations of private interests are behind www.europarl.europa.eu's bot
  # check: a [gap]. A failure is a [gap] line, never the run's.
  python3 tools/member_intel.py eu \
    || echo "  [gap] member-intel: eu not fully read; last week's rows kept"
  python3 tools/eu_triage.py
  # The shared agenda (tools/country_agenda.py eu, src/agendas/eu.py, 19 October
  # 2026): maps eu_agenda and eu_committees into country_agenda for the
  # countdown tables, before the edition. A failure is a [gap], never the run's.
  python3 tools/country_agenda.py eu || echo "  [gap] the shared agenda step failed for eu"
  python3 tools/eu_monitor.py --edition --dm
  # The old "How did your MEP vote?" tracker (tools/make_eu_tracker.py) is gone
  # (23 October 2026: Chris, 'Remove the partner vote trackers'): eu-votes.html is the shared
  # template's, built by tools/make_country_votes.py (Sunday editions-session-judge, every deploy).
  python3 tools/make_eu_5ca.py
) || rc=1
# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /eu/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py eu --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] eu-ministers recorded gaps or failed; the Ministers page shows the last read"
# Length of service (tools/member_service.py, src/member_service.py, 21 October
# 2026): every EP term and dated political group of each MEP from the EP's open
# data (one request an MEP at the API's Crawl-delay of 2 s, every four weeks,
# within a 20-minute budget: MEPs not reached keep last run's rows). A failure
# is a [gap] line and never costs the store.
python3 tools/member_service.py eu \
  || echo "  [gap] member-service: eu not fully read; last run's rows kept"
# Member profiles (tools/member_profiles.py, src/member_profiles.py, 21 October
# 2026): profiles/eu/, one per MEP with a record on our ground (votes with the
# verdicts, questions, declared conflicts of interest), with the national party,
# the group on the day, length of service and the 5CA placement from
# briefs/eu-5ca.csv (written above). Offline, from the store just collected;
# never posted or DMed. A failure is a [gap] line and never costs the store.
python3 tools/member_profiles.py eu \
  || echo "  [gap] member-profiles: the EU profiles failed to render; the store is still published"
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py,
# 22 October 2026, UK-parity package 11): the Parliament's watched and tier-1
# roll calls not briefed yet (the daily job, jobs/vote-briefs-daily.sh, briefs
# most of them the day they are taken), one DM to Chris alone, de-duplicated in
# data/vote-briefs/eu.json; and data/vote-briefs/eu-parents.json for the daily
# reader (MEP names and groups, recent adopted texts). A failure is a [gap].
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
python3 tools/country_vote_briefs.py --country eu --send \
  || echo "  [gap] vote briefs failed for eu; the next run retries"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py, 21
# October 2026): a draft RF4 brief in briefs/ for each new watched or tier-1
# bill (this edition's own bill table, src/country_briefs.own_bills), NOT
# READY until its direction is confirmed in config/eu_stance.yaml; unedited
# briefs are refreshed. Offline, from the store as it stands; sends nothing.
# A failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc eu \
  || echo "  [gap] country-briefs failed for eu; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, after the edition, from the store as it stands; sends nothing, no
# social clips. A failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc eu \
  || echo "  [gap] debate packs failed for eu; last week's packs stand"

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
