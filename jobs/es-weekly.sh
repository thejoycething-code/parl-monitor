#!/bin/bash
# Spain weekly: legislative initiatives, plenary votes with every deputy's
# position, and deputies of the Congreso de los Diputados
# (tools/es_rollcalls.py), the seventeen regional parliaments' layer
# (tools/es_regions.py), then publish the raw archive and the store.
#
# Called by .github/workflows/es-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh es-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     ES_RECLASSIFY=true    re-derive every stored ES initiative's and
#                           division's areas, and the regional layer's, offline,
#                           before the pull (after config/taxonomy-es.yaml or
#                           watchlist-es changes)
#
# The first run backfills the XV legislature: 146 voting days and about
# 3,000 vote files at one request a second. The budget (45 minutes) stops it
# cleanly and the next run resumes from the store, so the backfill is spread
# over two or three runs rather than hammering congreso.es in one.
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero.
# mini_run: commit editions profiles briefs reviews
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Spain weekly}"
if [ "${ES_RECLASSIFY:-}" = "true" ]; then
  python3 tools/es_rollcalls.py --reclassify
  python3 tools/es_regions.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The third argument keeps 300 s for the regional step below and 300 for
# the forward regional agendas.
python3 tools/es_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 600)" || rc=$?
# Past legislatures' deputies from their own votes (offline, idempotent; 20
# December 2026): the open-data members files list the current one only.
python3 tools/es_rollcalls.py --past-members || rc=$?
# The regional layer (tools/es_regions.py, docs/spain-regions-scope.md): the
# seventeen communities' laws from the BOE's open-data summaries and the bills
# in passage that Andalucía, Canarias, La Rioja, Cantabria and the Corts
# Valencianes list, into the esr_* tables, for the edition's "Regional
# parliaments" section. About a minute (one BOE request per issue since the
# last read, five list pages). Its failure or gaps are [gap] lines, never the
# run's: the Congreso's store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/es_regions.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || echo "  [gap] es-regions: the regional layer recorded gaps or failed; last run's rows stand"
fi
# The regional deputies and their parties (tools/esr_members.py, 4 December
# 2026), for the name plate of a clip whose source gives the name only: each
# parliament's own list where it answers, the Spanish Wikipedia, else Wikidata.
# About fifteen requests. A region not read keeps its rows and is a [gap] line.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/esr_members.py \
    || echo "  [gap] esr-members: some regions were not read; their stored rows stand"
fi
# The regional parliaments' plenary speeches on our ground (tools/esr_chamber.py,
# 11 December 2026): each region's new Diarios since the last read (Canarias'
# API, the Andalucía, Aragón and Castilla-La Mancha PDFs, Galicia's Wayback
# copies). At most five minutes; what is left is read next week, or by
# jobs/esr-chamber-backfill.sh.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/esr_chamber.py --max-docs 10 --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || echo "  [gap] esr-chamber: some regional Diarios were not read; next run"
fi
# Their questions on our ground (tools/esr_questions.py, 11 December 2026): the
# newest list pages of each type in Cantabria, Andalucía, La Rioja, Canarias,
# Aragón, Extremadura and Castilla y León; item pages only for questions on our ground.
# Ten minutes (14 December 2026): Castilla-La Mancha's list can't be sorted, so its whole year is read.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/esr_questions.py --pages 2 --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" \
    || echo "  [gap] esr-questions: some regional question lists were not read; next run"
fi
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the regional parliaments' upcoming plenary and committee agendas, orders of
# the day and session calendars into regional_agenda, for the countdown. At
# most five minutes (kept back from the collector's budget above); a region
# not read is a [gap] line and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh es "$SECONDS"
# What a vote is ON, not just its title (16 October 2026, tools/amendment_text.py,
# src/amendtext_es.py): for votes whose titles only name an amendment, motion or
# order of the day, the amendments publications of each bill's BOCG (the XV Congreso is dissolved: nothing new until a new one sits), matched with the country's taxonomy; a tier-1 term in
# the text's purpose adds its areas to the vote (amendment_text). After the
# collector and any reclassify, because it re-applies every cached match the
# collector's upsert reset. New reads within its budget; the rest wait a week.
# Its failure (exit other than 0 or 3) is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc es --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# The week ahead (src/agenda.py, tools/country_agenda.py): the agenda read
# into the store after the collector, so its bills match this week's store
# and the edition below shows it. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py es || echo "  [gap] the week-ahead agenda step failed"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the Congreso's odsDiputados files, every four weeks;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py es \
    || echo "  [gap] member-service: es not fully read; last run's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/es/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py es \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/es.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country es --send \
    || echo "  [gap] vote briefs failed for es; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "es-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "es-rollcalls recorded gaps; publishing what it stored"
# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /es/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py es --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] es-ministers recorded gaps or failed; the Ministers page shows the last read"
# Court rulings (tools/country_courts.py, src/court_sources/es.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into es_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py es --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] es-courts recorded gaps or failed; the next run retries"
# Written questions to the Government (23 October 2026: Chris, "source the
# data where we are short"; tools/es_history.py THE WEEKLY STEP): the XV
# legislature's newest questions from the Congreso's own search (robots.txt
# allows it; 3 s a request), back 35 days, those on our ground into
# es_hist_questions for the questions page. Skipped on GitHub (the Mini's
# next run catches up). At most five minutes; never fatal.
if [ "${GITHUB_ACTIONS:-}" != "true" ]; then
  python3 tools/es_history.py --questions --legislature 15 --recent 35 \
    --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || echo "  [gap] es-questions recorded gaps or failed; the next run retries"
  # The Government's answers to those questions (23 October 2026: Chris, "Do
  # whatever else is possible for parity"; tools/pq_answers.py,
  # src/pq_answers_es.py): each question's record page on www.congreso.es and
  # the reply the BOCG Serie D lists for it, 3 s a request, newest first, at
  # most five minutes; the rest next week. Exit 3 is gaps recorded.
  r=0
  python3 tools/pq_answers.py --cc es --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] es-pq-answers exited $r; last week's reads stand"
  fi
fi
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh es
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh es
# The weekly edition (src/country_edition.py, tools/es_monitor.py), to Chris
# alone by DM, archived to editions/. Once a day: an edition already
# committed for today is rewritten, not resent. A failed render never stops
# the publish below.
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
TODAY=$(date +%Y-%m-%d)
# THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
# review on, --dm writes reviews/es-review-<date>.md instead of sending, and
# jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
if git ls-files --error-unmatch "editions/es-monitor-$TODAY.md" >/dev/null 2>&1; then
  echo "edition for $TODAY already committed: rewriting it, not resending the DM"
  python3 tools/es_monitor.py --edition \
    || echo "  [gap] es-monitor: the edition failed to render; the store is still published"
else
  python3 tools/es_monitor.py --edition --dm \
    || echo "  [gap] es-monitor: the edition or its DM failed; the store is still published"
fi
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/es_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc es \
  || echo "  [gap] country-briefs failed for es; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc es \
  || echo "  [gap] debate packs failed for es; last week's packs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
