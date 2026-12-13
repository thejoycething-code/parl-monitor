#!/bin/bash
# Colombia weekly: the Senate's roll calls printed in the Gaceta del Congreso
# since September 2024 (tools/co_gaceta.py), both chambers' bill registers,
# Cámara plenary attendance and the Senate's published roll calls
# (tools/co_rollcalls.py), both
# chambers' committee seats and their sittings ahead (since 21 October 2026),
# then publish the raw archive and the store.
#
# Called by .github/workflows/co-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh co-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards.
#
#     CO_RECLASSIFY=true    re-derive every stored CO bill's and division's
#                           areas, offline, before the pull (after a
#                           taxonomy-es or watchlist-co change). Divisions
#                           are classified on their bill's title and objeto,
#                           looked up once by the collector (21 October 2026)
#     CO_PUBLISH=false      collect only. The GitHub workflow sets it and
#                           publishes in its own steps, under the same
#                           condition as its commit step, as every store
#                           workflow there does. On the Mini, publishing is
#                           this script's last step, as mini_run.sh requires.
#
# Exit codes on the Mini. The collector exits 3 when it stored what it could
# and recorded gaps (in the gaps table and as [gap] lines in the log): that
# run is still published, and this script exits 0 so mini_run.sh commits the
# sidecars with it. Any other failure publishes NOTHING and exits non-zero: a
# half-written store is not worth a published store whose sidecar never got
# committed, and the next run re-reads whatever this one missed. With
# CO_PUBLISH=false the collector's exit code is passed straight through, so a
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
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Colombia weekly}"
if [ "${CO_RECLASSIFY:-}" = "true" ]; then
  python3 tools/country_petitions.py co --reclassify
  python3 tools/country_gov_docs.py co --reclassify
  python3 tools/co_rollcalls.py --reclassify
fi
rc=0
# The Senate's roll calls since September 2024 (tools/co_gaceta.py, 13
# November 2026): the week's new Gaceta del Congreso issues, each classified
# from page 1, so the nightly reader knows which are Senate actas.
# Classified only (--no-read), five
# minutes at most (a week adds about 50 issues): a Senate acta is a 100 to
# 500 s download, too long for this hour, so the ones found stay owed for the
# nightly jobs/co-gaceta-backfill.sh. Never fatal: a failure or a gap is a
# [gap] line and the issues stay owed.
python3 tools/co_gaceta.py --no-read --budget-seconds 300 \
  || echo "  [gap] co-gaceta recorded gaps or failed; the next run retries"
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 30 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# Since 21 October 2026 five minutes are kept back from it (the third argument)
# for the committee seats and the agenda below.
python3 tools/co_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 1800 "$SECONDS" 300)" || rc=$?
# X8/CO4 (10 October 2026): the Corte Constitucional's exhortations to
# Congress (tools/co_courts.py, one request).
# Gaps go to the store; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/co_courts.py \
    || echo "  [gap] co-courts recorded gaps or failed; the next run retries"
  # Every other ruling since 13 December 2026, by the Court's own subject
  # headings (tools/co_rulings.py: the open list, then up to 60 pages' tops).
  python3 tools/co_rulings.py --budget-seconds "$(bash tools/collector_budget.sh 240 "$SECONDS" 300)" \
    || echo "  [gap] co-rulings recorded gaps or failed; the next run retries"
fi
# Committee seats (tools/member_intel.py co, src/member_intel.fetch_co, 21
# October 2026): both chambers' committees with their members, from the
# Cámara's committee pages and the Senate's (about 50 requests, two minutes),
# into mi_groups before the profiles read them. Then the sittings ahead
# (tools/country_agenda.py co, src/agendas/co.py): the Cámara's events
# calendar and the Senate's weekly agenda into country_agenda, after the
# collector so the bills they name match this week's co_bills, for the Latam
# monitor's countdown (about 15 requests, under a minute). Each within the
# five minutes kept back above; with a minute or less left a step is skipped.
# A failure or a skip is a [gap] line; last week's rows stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  if [ "$(bash tools/collector_budget.sh 180 "$SECONDS")" -le 60 ]; then
    echo "  [gap] member-intel: co skipped, no time left this run (${SECONDS}s spent); last week's rows kept"
  else
    python3 tools/member_intel.py co \
      || echo "  [gap] member-intel: co not fully read; last week's rows kept"
  fi
  if [ "$(bash tools/collector_budget.sh 120 "$SECONDS")" -le 60 ]; then
    echo "  [gap] co-agenda: skipped, no time left this run (${SECONDS}s spent); last week's points kept"
  else
    python3 tools/country_agenda.py co || echo "  [gap] the week-ahead agenda step failed"
  fi
fi
# What was said in both chambers' plenaries (tools/co_chamber.py, 13 December
# 2026): up to six newly printed actas of the Gaceta ledger above.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/co_chamber.py --only speeches --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 600)" \
    || [ $? -eq 3 ] || echo "  [gap] co-chamber failed; the next run retries"
fi
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/co.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country co --send \
    || echo "  [gap] latam-alerts failed for co; the next run retries"
fi
# Attendance (tools/country_attendance.py, src/attendance.py): Colombia's plenary attendance, copied from co_attendance (no fetch),
# into att_sittings / att_marks / att_referrals before the profiles read them. A failure is a
# [gap] line; last week's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_attendance.py co \
    || echo "  [gap] attendance: co not fully read; last week's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/co/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py co \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
# Petitions and consultations (tools/country_petitions.py, src/petitions.py):
# SUCOP's draft regulations open for comment, read into the store for the
# monthly Latam edition (src/latam.py PETITIONS), which shows the new ones on
# our ground and their deadlines. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_petitions.py co || echo "  [gap] the petitions step failed"
fi
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh co
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh co
if [ "${CO_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "co-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "co-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/co_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc co \
  || echo "  [gap] country-briefs failed for co; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
