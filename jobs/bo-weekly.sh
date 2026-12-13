#!/bin/bash
# Bolivia weekly: members and proyectos de ley of both chambers of the
# Asamblea Legislativa Plurinacional (tools/bo_rollcalls.py), then publish
# the raw archive and the store. There are no roll calls to collect: neither
# chamber publishes per-member votes (docs/bolivia-scope.md).
#
# Called by .github/workflows/bo-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh bo-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards. (The pattern of
# jobs/au-weekly.sh, 9 October 2026.)
#
#     BO_RECLASSIFY=true    re-derive every stored BO bill's areas, offline,
#                           before the pull (after a taxonomy or watchlist-bo
#                           change, or the day taxonomy-es lands)
#     BO_BACKFILL=true      read every Diputados bill record since 2020 (55
#                           pages, about four minutes), not only the current
#                           legislative year and the last three weeks' moves.
#                           Once, on the first run; the store keeps them.
#     BO_PUBLISH=false      collect only. The GitHub workflow sets it and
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
# BO_PUBLISH=false the collector's exit code is passed straight through, so a
# gap turns the GitHub step red and the failure alert hears of it.
# mini_run: commit briefs
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on
# the workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here
# or the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Bolivia weekly}"
if [ "${BO_RECLASSIFY:-}" = "true" ]; then
  python3 tools/bo_rollcalls.py --reclassify
fi
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 30 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
args=(--budget-seconds "$(bash tools/collector_budget.sh 1800 "$SECONDS")")
[ "${BO_BACKFILL:-}" = "true" ] && args+=(--backfill)
qargs=()
[ "${BO_BACKFILL:-}" = "true" ] && qargs+=(--backfill)
rc=0
python3 tools/bo_rollcalls.py "${args[@]}" || rc=$?
# BO4 (10 October 2026): written questions, both chambers
# (tools/bo_questions.py); the backfill flag reads every page once.
# Gaps go to the store; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/bo_questions.py "${qargs[@]}" \
    || echo "  [gap] bo-questions recorded gaps or failed; the next run retries"
fi
# What was said in the Diputados' plenary, and the rolls called aloud
# (tools/bo_chamber.py, 13 December 2026): the month's volume of El Redactor
# when a new one is out. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/bo_chamber.py --only speeches \
    --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" \
    || [ $? -eq 3 ] || echo "  [gap] bo-chamber failed; the next run retries"
fi
# The executive's replies to the Senate's written questions on our ground
# (20 October 2026, tools/pq_answers.py, src/pq_answers_bo.py): the answer
# bundle the Senate's API links, newest first within five minutes, the rest
# next week. Exit 3 is gaps recorded; a failure never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/pq_answers.py --cc bo --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || [ $? -eq 3 ] || echo "  [gap] bo-pq-answers failed; last week's answers stand"
fi
# Instant Latam alerts (tools/latam_alerts.py): this country's watched and
# tier-1 items, a short DM each to Chris alone, de-duplicated in
# data/latam-alerts/bo.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/latam_alerts.py --country bo --send \
    || echo "  [gap] latam-alerts failed for bo; the next run retries"
fi
if [ "${BO_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "bo-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "bo-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/bo_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc bo \
  || echo "  [gap] country-briefs failed for bo; last week's briefs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
