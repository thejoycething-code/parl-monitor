#!/bin/bash
# Peru weekly: members of both chambers, proyectos de ley and plenary votes
# of the Congress (tools/pe_rollcalls.py), the Tribunal Constitucional's
# press notes, the regional governments' council acts (PE4,
# tools/pe_regions.py), then publish the raw archive and the store.
#
# Called by .github/workflows/pe-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh pe-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards. (The pattern of
# jobs/au-weekly.sh, 9 October 2026.)
#
#     PE_RECLASSIFY=true    re-derive every stored PE proyecto's, vote's and
#                           regional norm's areas, offline, before the pull (after a taxonomy
#                           or watchlist-pe change, or the day taxonomy-es lands)
#     PE_PUBLISH=false      collect only. The GitHub workflow sets it and
#                           publishes in its own steps, under the same
#                           condition as its commit step, as every store
#                           workflow there does (tests/test_workflow_guards.py
#                           StorePublishGuardTests). On the Mini, publishing is
#                           this script's last step, as mini_run.sh requires.
#
# Exit codes on the Mini. The collector exits 3 when it stored what it could
# and recorded gaps (in the gaps table and as [gap] lines in the log): that
# run is still published, and this script exits 0 so mini_run.sh commits the
# sidecars with it. Any other failure publishes NOTHING and exits non-zero: a
# half-written store is not worth a published store whose sidecar never got
# committed, and the next run re-reads whatever this one missed. With
# PE_PUBLISH=false the collector's exit code is passed straight through, so a
# gap turns the GitHub step red and the failure alert hears of it.
# mini_run: commit profiles briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped by db_state.py --push) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Peru weekly}"
if [ "${PE_RECLASSIFY:-}" = "true" ]; then
  python3 tools/pe_rollcalls.py --reclassify
  python3 tools/pe_regions.py --reclassify
  python3 tools/pe_questions.py --reclassify
  python3 tools/country_petitions.py pe --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The third argument keeps the regional step's 300 s (PE4, below) and the
# answers' 300 s (20 October 2026) out of it.
python3 tools/pe_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 900)" || rc=$?
# X8 (10 October 2026): the Tribunal Constitucional's press notes on rulings
# and hearings (tools/pe_courts.py; Crawl-delay 30 s, about four minutes).
# Gaps go to the store; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pe_courts.py \
    || echo "  [gap] pe-courts recorded gaps or failed; the next run retries"
fi
# The Tribunal's judgments themselves (22 December 2026, PR 2133): the newest
# page of its jurisprudence search for each of our terms
# (tools/pe_tc_rulings.py --weekly; ~335 requests 2 s apart, cut at ten
# minutes, the rest recorded as a gap). Weekly only (*_rulings in
# config/sweep-weekly-only.txt). A failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pe_tc_rulings.py --weekly --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" \
    || echo "  [gap] pe-tc-rulings recorded gaps or failed; the next run retries"
fi
# PE4 (12 October 2026): the 25 regional governments' and Lima
# Metropolitana's ordenanzas, acuerdos and decretos (tools/pe_regions.py):
# one El Peruano Normas Legales request for the last fortnight, then the
# council-act pages of each institution on gob.pe, 3 s apart (about 65
# requests, four to five minutes; the budget cuts the gob.pe pass short and
# records the gap). Before the vote briefs and alerts, so a tier-1 regional
# ordinance alerts this run. Gaps go to the store; a failure never stops
# the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pe_regions.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || echo "  [gap] pe-regions recorded gaps or failed; the next run retries"
fi
# Written requests for information and the sector's answers (20 October
# 2026, branch gaps-latam): both chambers' pedidos de información from the
# Congreso's pedidos service (tools/pe_questions.py, three or four listing
# requests and a detail per new request on our ground), then the answers'
# texts (tools/pq_answers.py, src/pq_answers_pe.py) within five minutes.
# Gaps go to the store; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pe_questions.py \
    || echo "  [gap] pe-questions recorded gaps or failed; the next run retries"
  python3 tools/pq_answers.py --cc pe --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || [ $? -eq 3 ] || echo "  [gap] pe-pq-answers failed; last week's answers stand"
fi
# What was said in the two chambers (tools/pe_chamber.py, 14 December 2026):
# the Senate's and the Diputados' new transcripts, two pages and the PDFs not
# read yet; the years before by the history backfill. Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pe_chamber.py --only speeches --budget-seconds "$(bash tools/collector_budget.sh 240 "$SECONDS" 300)" \
    || [ $? -eq 3 ] || echo "  [gap] pe-chamber failed; the next run retries"
  # The Senate committees' actas (19 December 2026): 17 pages and the actas not read yet.
  python3 tools/pe_chamber.py --only committees --budget-seconds "$(bash tools/collector_budget.sh 180 "$SECONDS" 300)" \
    || [ $? -eq 3 ] || echo "  [gap] pe-chamber committees failed; the next run retries"
  # The Cámara's committee minutes, from the session viewer (20 December 2026).
  python3 tools/pe_chamber.py --only camara-committees --budget-seconds "$(bash tools/collector_budget.sh 240 "$SECONDS" 300)" \
    || [ $? -eq 3 ] || echo "  [gap] pe-chamber camara-committees failed; the next run retries"
fi
# Ministers (29 October 2026, tools/pull_latam_ministers.py) for the Latam
# edition's Ministers page (src/country_ministers_page.py): gob.pe's list and each minister's page (20 requests), at least
# 3 s apart through src/robots_guard. Name, post, start date and appointing
# instrument only. A refused or unreadable page is a [gap] that keeps the
# stored rows (exit 3); never the run's.
r=0
python3 tools/pull_latam_ministers.py --country pe || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] latam-ministers (pe) exited $r; the Ministers page shows the last read"
fi
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the regional parliaments' upcoming plenary and committee agendas, orders of
# the day and session calendars into regional_agenda, for the countdown. At
# most five minutes (kept back from the collector's budget above); a region
# not read is a [gap] line and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh pe "$SECONDS"
# X7 (10 October 2026): Tesseract over the scan-only vote records
# (tools/pe_ocr.py). Without tesseract it prints one [skip] line and exits 0.
# Gaps go to the store; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pe_ocr.py \
    || echo "  [gap] pe-ocr recorded gaps or failed; the next run retries"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/pe.json (committed with data/). Before the alerts:
# a vote briefed here is not alerted again. Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country pe --send \
    || echo "  [gap] vote briefs failed for pe; the next run retries"
fi
# Petitions and initiatives (tools/country_petitions.py, src/petitions.py,
# src/petition_sources/pe.py; parity package 8, 21 October 2026): citizens'
# legislative initiatives filed in the Congress, read into the store for the
# monthly Latam edition (src/latam.py PETITIONS). Never fatal: a failure is a
# [gap] line, never the run's.
python3 tools/country_petitions.py pe || echo "  [gap] the petitions step failed"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh pe
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh pe
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/pe.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country pe --send \
    || echo "  [gap] latam-alerts failed for pe; the next run retries"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the roster's period already in the store, no fetch;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py pe \
    || echo "  [gap] member-service: pe not fully read; last run's rows kept"
fi
# The sittings ahead (tools/country_agenda.py pe, src/agenda.py; 23 October 2026:
# Chris, 'source the data where we are short'): both chambers' Agenda del Pleno PDFs (src/agendas/pe.py: two media-list requests and one PDF a sitting, at most six),
# into country_agenda after the collector so the bills they name match this
# week's store, for the Latam monitor's countdown. A failure is a [gap] line;
# last week's points stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py pe || echo "  [gap] the week-ahead agenda step failed"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/pe/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py pe \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "${PE_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "pe-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "pe-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/pe_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc pe \
  || echo "  [gap] country-briefs failed for pe; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
