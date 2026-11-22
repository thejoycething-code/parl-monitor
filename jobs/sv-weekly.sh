#!/bin/bash
# El Salvador weekly: recorded plenary votes with every deputy's position,
# the dictámenes and piezas they decide, and the deputies of the Asamblea
# Legislativa (tools/sv_rollcalls.py), then publish the raw archive and the
# store.
#
# Called by .github/workflows/sv-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh sv-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     SV_RECLASSIFY=true    re-derive every stored SV dictamen's, pieza's and
#                           vote's areas, offline, before the pull (after
#                           config/taxonomy-es.yaml or watchlist-sv changes)
#
# The first run backfills the 2024-2027 legislature: 784 votes (one PDF
# each, about 400 KB, not archived) and every one of its 890 days from the
# session archive (about 37 s a sitting day, 1 s a day without one). About
# four hours in all: the budget (at most 45 minutes, about 35 on the Mini;
# half of it at most for the archive) stops each run cleanly and the next
# resumes from the store, so the backfill takes about seven Sundays
# (docs/el-salvador-scope.md).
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
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-El Salvador weekly}"
if [ "${SV_RECLASSIFY:-}" = "true" ]; then
  python3 tools/sv_rollcalls.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
python3 tools/sv_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS")" || rc=$?
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/sv.json (committed with data/). Before the alerts:
# a vote briefed here is not alerted again. Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country sv --send \
    || echo "  [gap] vote briefs failed for sv; the next run retries"
fi
# Government publications and secondary legislation (20 October 2026, branch
# gaps-latam): El Salvador's Diario Oficial, each issue's SUMARIO (src/gov_doc_sources/sv.py: the
# site's issue list and the issue PDFs; the free archive runs about three
# weeks late) into gov_docs, then the instruments on our ground into
# sec_leg (src/secondary_leg_sources/sv.py, a mirror). Never fatal: a source
# that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh sv
bash tools/secondary_leg_step.sh sv
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/sv.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country sv --send \
    || echo "  [gap] latam-alerts failed for sv; the next run retries"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/sv/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py sv \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "sv-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "sv-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/sv_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc sv \
  || echo "  [gap] country-briefs failed for sv; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
