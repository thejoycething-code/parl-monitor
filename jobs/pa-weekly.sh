#!/bin/bash
# Panama weekly: deputies, every anteproyecto and proyecto de ley of the
# current term with stage histories where a stage moved, and the plenary's
# orden del dia (tools/pa_rollcalls.py), then publish the raw archive and the
# store. There are no recorded votes to collect: the Asamblea publishes none
# (docs/panama-scope.md).
#
# Called by .github/workflows/pa-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh pa-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     PA_RECLASSIFY=true    re-derive every stored PA bill's areas, offline,
#                           before the pull (after a Spanish taxonomy or
#                           watchlist-pa change)
#
# Each run walks all of segLegis (47 pages on 9 October 2026, about five
# minutes; the site's paging postbacks are slow and sometimes drop a TLS
# handshake, which the collector retries). The budget (45 minutes) is far
# above that and stops the run cleanly if the site crawls.
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero.
# mini_run: commit briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Panama weekly}"
if [ "${PA_RECLASSIFY:-}" = "true" ]; then
  python3 tools/pa_rollcalls.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
python3 tools/pa_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS")" || rc=$?
# The plenary's vote tallies (20 October 2026, branch gaps-latam), and the
# committees' counts on prohijamientos and first debates (13 November 2026):
# the totals each acta prints, from Legispan's plenary and committee records
# (tools/pa_tallies.py; the Asamblea publishes no member positions), tied to
# the bill the acta names. A few pages of about 3 MB; gaps go to the store;
# a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pa_tallies.py \
    || echo "  [gap] pa-tallies recorded gaps or failed; the next run retries"
  # What was said in those actas (tools/pa_chamber.py, 13 December 2026); the
  # years before by the history backfill.
  python3 tools/pa_chamber.py --only speeches --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS" 600)" \
    || [ $? -eq 3 ] || echo "  [gap] pa-chamber failed; the next run retries"
fi
# Government publications and secondary legislation (20 October 2026, branch
# gaps-latam): Panama's Gaceta Oficial, each new issue's CONTENIDO (src/gov_doc_sources/pa.py: the
# issue PDFs at their predictable address, walked from the ledger
# data/gov-docs-state/pa.json, committed with data/) into gov_docs, then the instruments on our ground into
# sec_leg (src/secondary_leg_sources/pa.py, a mirror). Never fatal: a source
# that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh pa
bash tools/secondary_leg_step.sh pa
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/pa.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country pa --send \
    || echo "  [gap] latam-alerts failed for pa; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "pa-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "pa-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/pa_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc pa \
  || echo "  [gap] country-briefs failed for pa; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
