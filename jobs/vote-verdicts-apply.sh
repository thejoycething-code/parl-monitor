#!/bin/bash
# Apply a BATCH of vote verdicts scored elsewhere, on the Mac Mini, and
# publish the store (20 October 2026, branch `verdicts-faster`;
# src/vote_verdicts.py, tools/vote_verdicts.py).
#
#     VERDICTS_FILE=~/runner/answers.txt JOB_TIMEOUT=1800 \
#       ~/runner/parl-monitor/tools/mini_run.sh vote-verdicts-apply
#
# VERDICTS_FILE is a filled queue (`tools/vote_verdicts.py --queue-out PATH
# --all`, its four lines filled in per item) or a one-line answers file
# (`# vote-verdict-answers v1`, then `ID | WITH_US | CONFIDENCE | POSITION |
# WHY`; the format is in tools/vote_verdicts.py's docstring and
# docs/mac-mini.md). It must be under ~/runner/ (copy it there first): the
# job reads nothing else. Run by hand, no schedule and no plist.
#
# STRICT, as the daily judge: `--queue-in` checks every item (a malformed
# line, a duplicate, an area outside the vote's settled areas, a vote no
# longer pending, a group changed since the export: refused, logged as a
# [gap], left for the daily judge); every verdict is AUTOMATIC, not signed
# off, and a signed reading always wins. The rules run first, so a vote they
# now decide is not overwritten by the batch. The store is published only
# when at least one item was applied. Heartbeat "Vote verdicts apply"
# (tools/coverage.py ON_DEMAND); mini_run.sh commits data/ and DMs a failure.
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Vote verdicts apply}"
export PYTHONUNBUFFERED=1

RUNNER="${RUNNER_HOME:-$HOME/runner}"
[ -n "${VERDICTS_FILE:-}" ] || { echo "  [gap] VERDICTS_FILE is not set; nothing applied"; exit 2; }
FILE=$(python3 -c 'import os, sys; print(os.path.realpath(os.path.expanduser(sys.argv[1])))' "$VERDICTS_FILE")
ROOT=$(python3 -c 'import os, sys; print(os.path.realpath(sys.argv[1]))' "$RUNNER")
case "$FILE" in
  "$ROOT"/*) ;;
  *) echo "  [gap] $VERDICTS_FILE is not under $RUNNER; nothing applied"; exit 2 ;;
esac
[ -f "$FILE" ] || { echo "  [gap] no file at $FILE; nothing applied"; exit 2; }

python3 tools/vote_verdicts.py --rules || echo "  [gap] the vote-verdict rules failed for a country"
out=$(python3 tools/vote_verdicts.py --queue-in "$FILE")
qrc=$?
echo "$out"
[ "$qrc" -eq 0 ] || { echo "  [gap] the batch was not read; nothing published"; exit 1; }
got=$(sed -n 's/.*session queue: \([0-9][0-9]*\) item(s) scored.*/\1/p' <<<"$out" | tail -1)
if [ "${got:-0}" -eq 0 ]; then
  echo "  nothing applied; the store is not published"
  exit 0
fi
python3 tools/vote_verdicts.py --pending | head -1
python3 tools/db_state.py --push || exit 1
