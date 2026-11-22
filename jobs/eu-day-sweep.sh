#!/bin/bash
# EU day sweep: European Parliament roll calls and speeches for the days not
# yet swept, DM what lands on our ground, then publish the raw archive and the
# store.
#
# Called by .github/workflows/eu-day-sweep.yml and, on the Mac Mini, by
# tools/mini_run.sh eu-day-sweep. One script, two callers
# (docs/mac-mini-runner.md). Both fetch the store first; the caller commits
# the sidecars.
#
#     EU_SWEEP_SINCE=YYYY-MM-DD   first day to consider (default 7 days ago)
#     EU_SWEEP_LOGS=<dir>         where eu-pending.log and eu-sweep.log go (/tmp)
#
# Whatever the sweep completed IS published, even if it failed part-way:
# every write is an upsert, so a re-run completes the job.
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it, or
# tools/coverage.py would see this pipeline stop the day GitHub's backup skips.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU day sweep}"
LOGS="${EU_SWEEP_LOGS:-/tmp}"

# RAW_PULL_ARGS narrows the pull on a GitHub runner, where the whole
# archive outgrows the disk; its workflow sets it (24 October 2026: Chris,
# "Apply all these fixes"). Unset on the Mac Mini, which keeps the archive
# and pulls it all.
python3 tools/raw_state.py --pull ${RAW_PULL_ARGS:-} || exit 1

ARGS=()
[ -n "${EU_SWEEP_SINCE:-}" ] && ARGS+=(--since "$EU_SWEEP_SINCE")
python3 tools/eu_day_sweep.py "${ARGS[@]}" --dry-run | tee "$LOGS/eu-pending.log"
python3 tools/eu_day_sweep.py --dm "${ARGS[@]}" 2>&1 | tee "$LOGS/eu-sweep.log"
rc=$?

python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
