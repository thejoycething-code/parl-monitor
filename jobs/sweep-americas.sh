#!/bin/bash
# The Americas daily sweep (16 December 2026, Chris: "Daily regional sweeps
# (Europe, the Americas, Australia) that collect side by side and publish once
# per region"). Every day at 12:10 London, after the American chambers' late sittings (07:10 Eastern), the
# region's country weeklies run as DAILY runs (src/sweep.py): each reads back
# only to its last good run (plus two days), and skips the weekly-only steps
# (config/sweep-weekly-only.txt: rosters, profiles, courts, petitions,
# editions, briefs), so a daily run sends no DM. A country is left out on its
# own weekly's day (tools/sweep_plan.py). Members run side by side
# (SWEEP_PARALLEL, 3) on one store copy (tools/sweep_region.py), each
# publish deferred (MINI_CHAIN_DEFER=1); this job publishes once at its end:
# the raw archive, then the store. A member that fails does not stop the
# others; the job fails at the end, after publishing.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane,
# the merge and the one publish under the lock (tools/collect_save.sh), which
# publishes nothing when the sweep found nothing new.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Daily sweep Americas}"
failed=
python3 tools/sweep_region.py americas || failed=" members"
python3 tools/raw_state.py --push || failed="$failed raw-publish"
python3 tools/db_state.py --push || failed="$failed store-publish"
if [ -n "$failed" ]; then
  echo "daily sweep americas: failed:$failed"
  exit 1
fi
