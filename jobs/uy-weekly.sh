#!/bin/bash
# Uruguay weekly: the Cámara de Representantes' roll, pedidos de informes and
# Diario de Sesiones index (documentos.diputados.gub.uy), and every new law
# from IMPO (tools/uy_rollcalls.py), then publish the raw archive and the store.
#
# Called by .github/workflows/uy-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh uy-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     UY_RECLASSIFY=true    re-derive every stored UY question's and law's
#                           areas, offline, before the pull (after
#                           config/taxonomy-es.yaml or watchlist-uy changes)
#
# The first run backfills the laws from Ley 20.380 (September 2024): about
# 150 laws at IMPO's Crawl-delay of ten seconds. The budget (45 minutes)
# stops it cleanly and the next run resumes from the store.
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero.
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
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Uruguay weekly}"
export PYTHONUNBUFFERED=1
if [ "${UY_RECLASSIFY:-}" = "true" ]; then
  python3 tools/uy_rollcalls.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The decrees step's ten minutes (its cap, below) are passed as the later
# budget. Christopher, 20 October 2026: keep the laws' 45-minute cap and raise
# the job's limit instead: JOB_TIMEOUT 4800 in the plist (45 + 10 + the
# 25 minutes collector_budget.sh keeps for the publish and later steps), 80
# minutes on GitHub.
python3 tools/uy_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 600)" || rc=$?
# UY5 (10 October 2026): vote totals from the Diario de Sesiones PDFs
# (tools/uy_diario.py, up to four new Diarios a run).
# Gaps go to the store; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/uy_diario.py \
    || echo "  [gap] uy-diario recorded gaps or failed; the next run retries"
  # What was said in those Diarios (tools/uy_chamber.py, 13 December 2026), up
  # to four a run; the years before by the history backfill.
  python3 tools/uy_chamber.py --only speeches --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 600)" \
    || [ $? -eq 3 ] || echo "  [gap] uy-chamber failed; the next run retries"
fi
# The executive's replies to the pedidos de informes on our ground (23
# October 2026: Chris, "source the data where we are short";
# tools/pq_answers.py, src/pq_answers_uy.py): the answer PDF the Cámara's open
# data links for each one, newest first within five minutes, the rest next
# week. Exit 3 is gaps recorded; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pq_answers.py --cc uy --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || [ $? -eq 3 ] || echo "  [gap] uy-pq-answers failed; last week's answers stand"
fi
# Ministers (29 October 2026, tools/pull_latam_ministers.py) for the Latam
# edition's Ministers page (src/country_ministers_page.py): each ministry's Estructura del Organismo on gub.uy (14 requests), at least
# 3 s apart through src/robots_guard. Name, post, start date and appointing
# instrument only. A refused or unreadable page is a [gap] that keeps the
# stored rows (exit 3); never the run's.
r=0
python3 tools/pull_latam_ministers.py --country uy || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] latam-ministers (uy) exited $r; the Ministers page shows the last read"
fi
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 20 October 2026): the Executive's decrees from IMPO's decrees base
# (src/secondary_leg_sources/uy.py), walked at IMPO's Crawl-delay of ten
# seconds within a ten-minute cap, decrees on our ground into sec_leg.
# Never fatal: a failure is a [gap] line and a gaps row.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  bash tools/secondary_leg_step.sh uy 600
fi
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/uy.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country uy --send \
    || echo "  [gap] latam-alerts failed for uy; the next run retries"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/uy/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py uy \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "uy-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "uy-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/uy_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc uy \
  || echo "  [gap] country-briefs failed for uy; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
