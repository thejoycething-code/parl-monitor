#!/bin/bash
# Canada weekly on the Mac Mini (tools/mini_run.sh ca-weekly, Tuesdays 11:00 London).
#     CA_RECLASSIFY=true    re-derive stored Commons divisions' areas and re-gate their
#                           amendment text first (one-off, after a taxonomy or gate change)
# .github/workflows/ca-weekly.yml is the backup and skips itself when this has run
# (mini-check).
#
# THE SAME STEPS AS THE WORKFLOW'S SCHEDULED RUN, IN ITS ORDER
# (tests/test_mini_jobs.py holds the two together). As there, every step runs whatever the one before did.
# Whatever was gathered is published, as the workflow's guarded publish
# steps do.
# The dispatch-only backfills and repairs stay on GitHub. The petition
# judge no longer spends (paid AI off, 16 October 2026): without
# CA_TRIAGE_PAID=1 it leaves its rows to the free session judge
# (jobs/prov-session-judge.sh, Wednesdays 16:15). Then
# the edition and its DM (tools/ca_monitor.py), committed with the state.
#
# 16 October 2026 (branch ca-gaps): the shared country frameworks reach
# Canada through a reader adapter (src/editions/ca.py): the week ahead
# (tools/country_agenda.py ca, before the edition, which renders it as This
# week and Further afield), member profiles (profiles/ca/, committed) and the
# same-day vote briefs after the collectors (data/vote-briefs/ca.json; the
# daily job briefs the House's divisions the day they are taken). The vote
# pages, tracker and bill timelines are rebuilt for every country by the
# Sunday editions-session-judge job (tools/make_country_votes.py), Canada
# included: no step here.
#
# mini_run: commit editions profiles briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Canada weekly}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

# CA_RECLASSIFY=true (20 October 2026, as DE_RECLASSIFY, #251): re-derive
# every stored Commons division's areas offline (tools/ca_rollcalls.py
# --reclassify, from its subject, its watched bill key and any reviewed
# correction), then re-gate every cached motion text against them
# (tools/amendment_text.py --limit 0, no network), in that order: the
# reclassify rewrites the areas column, so the motion areas come back only
# from the re-gate. Hand-only, after a taxonomy or gate change. Unlike
# CA_RETAG (jobs/ca-backfill.sh, additive) it can take an area OFF a
# division whose subject no longer earns it; Senate votes are left alone
# (their bill titles are not re-read here).
if [ "${CA_RECLASSIFY:-}" = "true" ]; then
  python3 tools/ca_rollcalls.py --reclassify || exit 1
  python3 tools/amendment_text.py --cc ca --limit 0 || [ $? -eq 3 ] || exit 1
fi

rc=0
# EXIT CODES (22 October 2026). The collectors exit 3 when they stored what
# they could and recorded gaps (the gaps table and "[gap]" lines), the house
# pattern; anything else non-zero is a failure. On 22 October the House's
# hosts refused us and every House step exited 1 for its gaps (three of them
# with a traceback), so the run published its store and was still reported
# "FAILED at jobs/ca-weekly.sh: exit 1" with a failure alert. Now `collect`
# runs a step and keeps the two apart: gaps are said once at the end and the
# job exits 0, a failure still sets rc=1. The store is published either way.
gaps=0
collect() {
  "$@"
  local r=$?
  if [ "$r" -eq 3 ]; then gaps=1
  elif [ "$r" -ne 0 ]; then rc=1
  fi
  return 0
}
collect python3 tools/ca_rollcalls.py --session 45-1
collect python3 tools/ca_senate.py --session 45-1
collect python3 tools/ca_hansard.py --session 45-1
# The House from openparliament.ca (tools/ca_openparliament.py; 22 October
# 2026: Chris, openparliament.ca fallback while the House refuses us). Reads
# ONLY when the House refused the steps above today (a House host closed in
# this job's breaker file, or a 401/403/429 gap from ca_rollcalls or
# ca_hansard): the roster, new divisions with ballots on our ground, and the
# sittings after the last read, into the same tables, source='openparliament'.
# Since 22 October 2026 (Chris, more of the House from openparliament.ca while
# the House refuses us) also, each only when its own House source refused us
# today: the bills (when www.parl.ca, LEGISinfo, refused ca_rollcalls), the
# written questions printed in those sittings (no extra request), sitting
# MPs' contact details (each at most weekly) and the House committees'
# meetings, recent and ahead (the week ahead below reads those ahead when the
# House's notices refuse it). Never asks the House. api.openparliament.ca is
# a documented API by Chris's decision (src/robots_guard.DOCUMENTED_APIS).
# Since 22 October 2026 (Chris, 'Build all 4') also, with the committees'
# trigger, each meeting ahead's study titles from its page on
# openparliament.ca's main site (robots.txt read at run time, two seconds
# apart, each page at most daily), and the Thursday "Business of the House"
# exchange from the Hansard (no extra request for a sitting read here; one for
# an earlier Thursday), which the week ahead parses while the Projected Order
# of Business refuses us.
collect python3 tools/ca_openparliament.py --session 45-1 --if-refused
# Ballots for any STORED House division on our ground that has none (23
# October 2026): one that gained an area by reclassification after its
# session keeps positions_fetched=0, and a reading on it places nobody. From
# openparliament.ca; a division is stored only when its ballots match the
# House's own tally. Usually nothing to do.
collect python3 tools/ca_openparliament.py --backfill-ballots --minutes 10
collect python3 tools/ca_senate_debates.py --session 45-1 --budget-seconds 900
# Written questions and the government's answers (19 October 2026,
# tools/ca_chamber.py, tools/pq_answers.py, src/pq_answers_ca.py): the House's
# Written Questions pages for questions on our ground, then their responses'
# status, date and institution. Time-boxed, never fatal, skipped on GitHub
# (tools/chamber_step.sh); the next run's lookback reads what this one did not.
bash tools/chamber_step.sh ca "$SECONDS"
# Committee evidence (tools/ca_committees.py): House and joint committee
# meetings of the key nine, members' interventions to ca_speeches, witnesses
# only to ca_testimony. Budget-aware since 12 October 2026: at most 20
# minutes, less if the steps before it overran, keeping the judge's 20 and
# the publish (tools/collector_budget.sh; GitHub gets the cap unchanged). A
# meeting left unread is read next week; gaps are recorded, never fatal to
# the steps after it.
collect python3 tools/ca_committees.py --session 45-1 --budget-seconds "$(bash tools/collector_budget.sh 1200 "$SECONDS" 2700)"
# Senate committee transcripts (tools/ca_senate_committees.py, 12 October
# 2026): SOCI, LCJC and RIDR in full, SECD by study title. Senators'
# interventions to ca_speeches (chamber='senate', forum='committee'),
# witnesses only to ca_testimony. At most 15 minutes, less if the steps
# before it overran; the first runs are the 45-1 baseline, drained 40
# transcripts a week. Gaps recorded, never fatal to the steps after it.
collect python3 tools/ca_senate_committees.py --session 45-1 --budget-seconds "$(bash tools/collector_budget.sh 900 "$SECONDS" 1800)"
# Committee reports, House (the key nine) and Senate (SOCI, LCJC, RIDR), with
# their recommendations and any government response
# (tools/ca_committee_reports.py, 12 October 2026). At most 10 minutes.
collect python3 tools/ca_committee_reports.py --session 45-1 --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS" 1200)"
# The party each speaker held that day (tools/ca_speech_party.py, 16 December
# 2026), from their recorded votes and printed labels: the House prints it only
# the first time a member speaks, the Senate never. After every step that
# stores speeches. No request.
collect python3 tools/ca_speech_party.py
collect python3 tools/ca_courts.py
collect python3 tools/ca_petitions.py --limit 300
collect python3 tools/ca_gazette.py
# The Ministry, the parliamentary secretaries, the PMO's fuller titles and the
# Official Opposition's shadow cabinet (conservative.ca, approved 28 October 2026)
# (tools/pull_ca_ministers.py, 28 October 2026) for the Ministers page
# (src/country_ministers_page.py): six requests, two seconds apart per host,
# robots.txt asked at run time. A House list refused (the breaker, a 403, a
# challenge) is a [gap] that keeps the stored rows and marks nobody gone.
collect python3 tools/pull_ca_ministers.py
# The House's sitting calendar for this year and next (tools/pull_ca_house_calendar.py,
# 29 October 2026) for the Sitting calendar page's expected days and recesses
# (src/country_sittings_page.py): two requests, robots.txt asked at run time;
# a refused year is a [gap] that keeps its stored days.
collect python3 tools/pull_ca_house_calendar.py
# The Senate's sitting calendar PDFs for this year and next (tools/
# pull_ca_senate_calendar.py, 17 December 2026): fixed and possible sitting
# days for the same page; a year whose PDF is unreadable keeps its stored days.
collect python3 tools/pull_ca_senate_calendar.py
# Elections (tools/ca_elections.py, 28 October 2026; the edition's Elections
# page): Elections Canada's vacancy and by-election releases, its elections
# index and official results (each release and results table read once), and
# the provincial fixed dates in config/ca_elections.yaml, each looked for on
# its agency's page where robots.txt allows. About 10 requests a week.
collect python3 tools/ca_elections.py
# Riding results (28 October 2026): read whole once, then only when Elections
# Canada lists a new by-election (one index read a week).
collect python3 tools/pull_ca_seat_results.py
# Results before 2004 from Wikipedia (approved 28 October 2026): read once, when none is held.
collect python3 tools/pull_ca_wiki_history.py --if-empty
# What a vote is ON, not just its subject (19 October 2026, tools/amendment_text.py,
# src/amendtext_ca.py): for Commons divisions on a motion or amendment (an
# opposition motion, a report stage motion, a reasoned amendment ...) the
# motion's words from the vote's own page or the Journals, and for Senate
# amendments and motions the Journals of the Senate; a tier-1 term in what the
# motion says adds its areas to the vote (amendment_text). After the
# collectors, because it re-applies every cached match their upserts reset.
# New reads within its budget (each Commons vote page is about 700 KB); the
# rest wait a week. Exit 3 is "read with gaps"; any other failure is a [gap]
# line, never the run's.
r=0
python3 tools/amendment_text.py --cc ca --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS" 1200)" || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
fi
collect python3 tools/ca_triage.py --limit 2000 --budget-seconds 1200

# The 5CA sheets (tools/ca_5ca.py, data/5ca/ca-5ca-*.csv): offline, from the
# store just collected and judged, seconds to run, as us_5ca/ie_5ca/au_5ca
# run in their weeklies. Only SIGNED readings in config/ca_stance.yaml place
# anyone. A failure is a gap, never a lost week; last week's sheets stand.
python3 tools/ca_5ca.py --all || echo "  [gap] the 5CA sheets failed; last week's stand"

# The week ahead (src/agenda.py, src/agendas/ca.py, tools/country_agenda.py):
# House committee notices, the Projected Order of Business and the sitting
# calendar, the Senate's committee schedule and Order Paper, into the shared
# agenda table under cc='ca', robots.txt asked at run time. Before the
# edition, which renders it. A failure is a [gap] line; last week's read stands.
python3 tools/country_agenda.py ca || echo "  [gap] the week-ahead agenda step failed"
# Member intelligence (tools/member_intel.py ca, src/member_registers.py,
# 19 October 2026): the Ethics Commissioner's public registry (disclosure
# summaries, sponsored travel, gifts) for MPs, about 35 requests, never
# archived (the summaries carry spouses' sections, skipped at parse time);
# since 20 October 2026 also the Senate Ethics Officer's public disclosure
# summaries for senators (each senator's latest PDF, read once: about 75 on
# the first run within a 10-minute budget, then only new ones; scans and the
# family members' section never read). Before the profiles, which show it. A
# failure is a [gap] line.
python3 tools/member_intel.py ca \
  || echo "  [gap] member-intel: ca not fully read; last week's rows kept"
# The Library of Parliament's ParlInfo (tools/ca_parlinfo.py; 22 October 2026:
# Chris, 'Build all 4'): each sitting MP's ParlInfo id from Wikidata (P6616,
# one SPARQL request), then one profile page on lop.parl.ca as the gate,
# robots.txt asked at run time, three seconds apart. A bot check is a [gap]
# (exit 3), never worked around. Once the page answers (10 November 2026),
# up to 100 due MPs' profiles are read from its web API within seven minutes
# (offices, provincial service, committee seats -> mi_groups 'parlinfo').
collect python3 tools/ca_parlinfo.py
# Length of service (tools/member_service.py, src/member_service.py, 21 October 2026):
# every House of Commons seat of each sitting MP from the House's own member roles
# (one request a member, every four weeks, within a 10-minute budget: members not
# reached keep last run's rows), before the profiles read it. A failure is a
# [gap] line; last run's rows stand.
python3 tools/member_service.py ca \
  || echo "  [gap] member-service: ca not fully read; last run's rows kept"
# Senate attendance (tools/country_attendance.py ca, src/attendance.py, 22 October
# 2026): sencanada.ca only, robots.txt asked at run time. The minutes of SOCI,
# LCJC, RIDR and SECD meetings (who was present) and the Senators' Attendance
# register (each sitting day's mark per senator), at most 300 pages and 10
# minutes a run, one a second; the first runs backfill the session. Then the
# House of Commons' key committees (9 November 2026): the minutes of each
# meeting tools/ca_committees.py listed above, at most 150 a run, one a
# second (who was present; the House's sittings publish no roll). Before
# the profiles, which show it. A failure is a
# [gap] line; last week's rows stand.
python3 tools/country_attendance.py ca --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" \
  || echo "  [gap] attendance: ca not fully read; last week's rows kept"
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/ca/
# rewritten from the store just collected; never posted or DMed. A failure
# is a [gap] line and never costs the store.
python3 tools/member_profiles.py ca \
  || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"

# The edition (tools/ca_monitor.py, 9 October 2026): editions/ca-monitor-<date>.md
# from the store just collected and judged, and a DM to Christopher alone.
# SPEAKS ONCE A DAY, as jobs/us-weekly.sh does: an edition already committed
# for today means another run (the Mini, or GitHub's backup) has sent the DM,
# so it is rewritten, not resent. On the Mini the Slack token comes from
# ~/runner/env.
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# House and Senate divisions on our ground (watched, or tier 1) not briefed
# yet, written to data/briefs/ and sent in one DM to Chris alone,
# de-duplicated in data/vote-briefs/ca.json (shared with the daily job,
# committed with data/; the first pass seeds it silently). Never stops the run.
python3 tools/country_vote_briefs.py --country ca --send \
  || echo "  [gap] vote briefs failed for ca; the next run retries"
TODAY=$(date +%Y-%m-%d)
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh ca
# Reviewed single-item area corrections (config/ca_area_corrections.yaml
# `items:`, 17 December 2026), after every collector that could re-tag them.
python3 tools/ca_item_corrections.py || echo "  [gap] ca item corrections failed; the next run retries"
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh ca
if git ls-files --error-unmatch "editions/ca-monitor-$TODAY.md" >/dev/null 2>&1; then
  echo "edition for $TODAY already committed: rewriting it, not resending the DM"
  python3 tools/ca_monitor.py --edition || { echo "  [gap] the edition failed to render"; rc=1; }
else
  python3 tools/ca_monitor.py --edition --dm || { echo "  [gap] the edition or its DM failed"; rc=1; }
fi
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py, 21
# October 2026): a draft RF4 brief in briefs/ for each new watched or tier-1
# bill (this edition's own bill table, src/country_briefs.own_bills), NOT
# READY until its direction is confirmed in config/ca_stance.yaml; unedited
# briefs are refreshed. Offline, from the store as it stands; sends nothing.
# A failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc ca \
  || echo "  [gap] country-briefs failed for ca; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, after the edition, from the store as it stands; sends nothing, no
# social clips. A failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc ca \
  || echo "  [gap] debate packs failed for ca; last week's packs stand"

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
[ "$rc" -eq 0 ] && [ "$gaps" -eq 1 ] && echo "ca-weekly: stored and published with gaps (see the [gap] lines above and the gaps table)"
exit $rc
