#!/bin/bash
# The SAVE phase of a job that collected outside the Mini's lock
# (tools/mini_run.sh step 0c, tools/collect_stage.py; 14 November 2026). Run
# by the wrapper in place of jobs/<job>.sh, in the writers' clone, under the
# writers' lock, with the latest store just pulled: merge every finished
# stage of the job, put its raw files and repo files in place, then publish
# as every collector does: the raw archive, then the store. A stage the merge
# refused is reported after the publish (exit 5) and the wrapper queues the
# job again the old way.
set -o pipefail
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1
: "${COLLECT_STAGE:?COLLECT_STAGE (the staging folder) is required}"
rm -f "$COLLECT_STAGE/.conflict" "$COLLECT_STAGE/.published" "$COLLECT_STAGE/.raw-folders" \
      "$COLLECT_STAGE/.noop"
rc=0
python3 tools/collect_stage.py save || rc=$?
if [ "$rc" = 4 ]; then
  echo "save: nothing staged; nothing to publish"
  exit 0
fi
[ "$rc" = 0 ] || [ "$rc" = 5 ] || exit "$rc"
# Nothing new (16 December 2026, tools/collect_stage.py nothing_new): no stage
# was merged, so the store is the published one; its raw files are in place
# and go with the next publish of their day's folder.
if [ "$rc" = 0 ] && [ -f "$COLLECT_STAGE/.noop" ]; then
  echo "save: nothing new since the last publish; not publishing"
  : > "$COLLECT_STAGE/.published"
  exit 0
fi
# The heartbeat goes under the job's own pipeline name (its stage records it).
wf=$(cat "$COLLECT_STAGE/.workflow" 2>/dev/null)
[ -n "$wf" ] && export GITHUB_WORKFLOW="$wf"
prc=0
# Only the folders this save wrote into, as the deploy does (11 December
# 2026): looking at every folder, a save of two raw files spent 15 minutes
# under the lock sending a month of old ones, 439 MB each, whole.
raw_folders=$(cat "$COLLECT_STAGE/.raw-folders" 2>/dev/null)
if [ -n "$raw_folders" ]; then
  python3 tools/raw_state.py --push --only "$raw_folders" || prc=1
elif [ -f "$COLLECT_STAGE/.raw-folders" ]; then
  echo "save: no raw files; the raw archive is as published"
else
  python3 tools/raw_state.py --push || prc=1
fi
# Only the shards holding the tables the merge wrote are exported
# (tools/db_state.py SAVE_TABLES; 14 November 2026). A no-store job (no store
# here: mini_run sets it aside) merged nothing, so there is no store to publish.
if [ -f data/parl-monitor.db ]; then
  SAVE_TABLES="$COLLECT_STAGE/.tables" python3 tools/db_state.py --push || prc=1
else
  echo "save: a no-store job; the store is not published"
fi
[ "$prc" = 0 ] || exit 1
# The stages are retired by tools/mini_run.sh once the sidecars are pushed
# (10 December 2026: a save uploaded its store and retired its stages, then
# the Mini lost power before the sidecar went to main; main still named the
# old store, so the save was lost and nothing was left to apply again).
: > "$COLLECT_STAGE/.published"
[ -s "$COLLECT_STAGE/.conflict" ] && exit 5
exit 0
