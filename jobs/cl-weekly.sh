#!/bin/bash
# Chile weekly: deputies, senators, bills and Cámara and Senate votes of the
# National Congress (tools/cl_rollcalls.py), then publish the raw archive and
# the store.
#
# Called by .github/workflows/cl-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh cl-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     CL_RECLASSIFY=true    re-derive every stored Chile bill's and vote's
#                           areas, offline, before the pull (after the
#                           Spanish taxonomy or watchlist-cl changes)
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero: the next run
# re-reads whatever this one missed (the Cámara pull resumes from the store).
# mini_run: commit profiles briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Chile weekly}"
# THE JOB'S CLOCK (29 November 2026): tools/timed_step.py reads JOB_T0 and
# JOB_TIMEOUT to give each later step a cap and to keep the time the steps
# after it need, and prints "[step] name: N s" so a slow run names its cause.
# On 26 November the run was killed at 3600 s with no timings to say where.
export JOB_T0="$(date +%s)"
STEP="python3 tools/timed_step.py"
if [ "${CL_RECLASSIFY:-}" = "true" ]; then
  python3 tools/cl_rollcalls.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The third argument keeps 300 s for the amendment-text step below and 180 s
# for the resolutions step (23 October 2026).
python3 tools/cl_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 1500)" || rc=$?
# What a vote is ON, not just its title (20 October 2026, tools/amendment_text.py,
# src/amendtext_cl.py): the Cámara's votes on "Proyecto de Resolución N° 72" and
# "Proyecto de Acuerdo N° 20" carry no text in its open data, and www.camara.cl
# refuses us; the session diary the BCN publishes (datos.bcn.cl's SPARQL, weeks
# after the sitting) reads each one's title in full. Matched with taxonomy-es; a
# tier-1 term in that reading adds its areas to the vote (amendment_text). After
# the collector and any reclassify, before the briefs and alerts read the areas.
# New reads within its budget (the BCN asks 10 s between requests); the rest wait
# a week. Its failure (exit other than 0 or 3) is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc cl --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# The Cámara's resolutions (tools/cl_resolutions.py; 23 October 2026: RIS-IT
# Support / Cámara Unidad de Informática replies): the Unidad de Informática asked us to
# use the Open Data, never www.camara.cl. This year's and last year's
# proyectos de resolución (two lists) into cl_resolutions, then the authors
# of those the votes name (at most 40 details, 2 s apart), so the vote
# verdicts judge reads what a "Proyecto de Resolución N° 72" vote asked
# (src/vote_context.py). After the collector, before the briefs. A failure
# is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/cl_resolutions.py --budget-seconds "$(bash tools/collector_budget.sh 180 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] cl-resolutions failed (exit $r); last week's resolutions stand"
  fi
fi
# What was said in both chambers (tools/cl_chamber.py, 13 December 2026): up to
# 15 session diaries the BCN has published since last week; the years before by
# the history backfill. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  $STEP speeches 300 --keep 1500 -- python3 tools/cl_chamber.py --only speeches --budget-seconds 240 \
    || [ $? -eq 3 ] || echo "  [gap] cl-chamber failed; the next run retries"
  # The committees' reports on bills (19 December 2026): up to 15 new ones.
  $STEP committees 220 --keep 1500 -- python3 tools/cl_chamber.py --only committees --budget-seconds 180 \
    || [ $? -eq 3 ] || echo "  [gap] cl-chamber committees failed; the next run retries"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/cl.json (committed with data/). Before the alerts:
# a vote briefed here is not alerted again. Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  $STEP vote-briefs 120 --keep 900 -- python3 tools/country_vote_briefs.py --country cl --send \
    || echo "  [gap] vote briefs failed for cl; the next run retries"
fi
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
$STEP govdocs 400 --keep 900 -- bash tools/gov_docs_step.sh cl \
  || echo "  [gap] cl-govdocs did not finish in its time; last week's rows stand"
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
$STEP secleg 150 --keep 900 -- bash tools/secondary_leg_step.sh cl \
  || echo "  [gap] cl-secleg did not finish in its time; last week's rows stand"
# The Tribunal Constitucional's judgments (22 December 2026,
# tools/cl_tc_rulings.py): its public judgment search, the whole index
# (about 16 requests 2 s apart). Weekly only (*_rulings in
# config/sweep-weekly-only.txt). A failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/cl_tc_rulings.py \
    || echo "  [gap] cl-tc-rulings recorded gaps or failed; the next run retries"
fi
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/cl.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  $STEP latam-alerts 120 --keep 800 -- python3 tools/latam_alerts.py --country cl --send \
    || echo "  [gap] latam-alerts failed for cl; the next run retries"
fi
# Attendance (tools/country_attendance.py, src/attendance.py): the Cámara's plenary attendance (one request per new session) and committee attendance (opendata.camara.cl),
# into att_sittings / att_marks / att_referrals before the profiles read them. A failure is a
# [gap] line; last week's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  $STEP attendance 300 --keep 800 -- python3 tools/country_attendance.py cl \
    || echo "  [gap] attendance: cl not fully read; last week's rows kept"
fi
# Committee seats (tools/member_intel.py cl, src/member_intel.fetch_cl, 21
# October 2026, UK-parity package 7): every Senate committee with its members
# from the Senate's public web service (one request), into mi_groups before
# the profiles read them. Since 21 October 2026 (UK-parity package 8) also the
# legislators' own declared activities and companies from InfoProbidad
# (src/member_registers.fetch_cl): the 40 MB index and each new declaration,
# within 15 minutes; the first run reads about 200 pages, later weeks only
# new declarations. A failure is a [gap] line; last week's rows stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  $STEP member-intel 600 --keep 700 -- python3 tools/member_intel.py cl \
    || echo "  [gap] member-intel: cl not fully read; last week's rows kept"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the Cámara's militancias already in the store, no fetch;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  $STEP member-service 60 --keep 600 -- python3 tools/member_service.py cl \
    || echo "  [gap] member-service: cl not fully read; last run's rows kept"
fi
# The sittings ahead (tools/country_agenda.py cl, src/agenda.py; 23 October 2026:
# Chris, 'source the data where we are short'): the Cámara's plenary sittings convened ahead (src/agendas/cl.py: one open-data request; no business: the tabla is behind Cloudflare),
# into country_agenda after the collector so the bills they name match this
# week's store, for the Latam monitor's countdown. A failure is a [gap] line;
# last week's points stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  $STEP country-agenda 60 --keep 600 -- python3 tools/country_agenda.py cl || echo "  [gap] the week-ahead agenda step failed"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/cl/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  # X6: senators' party history from the BCN (tools/cl_senate_parties.py).
  $STEP senate-parties 120 --keep 500 -- python3 tools/cl_senate_parties.py \
    || echo "  [gap] cl-senate-parties: the BCN query failed; Senate parties stay as listed"
  $STEP member-profiles 400 --keep 120 -- python3 tools/member_profiles.py cl \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "cl-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "cl-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/cl_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
$STEP country-briefs 150 -- python3 tools/country_briefs.py --cc cl \
  || echo "  [gap] country-briefs failed for cl; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
