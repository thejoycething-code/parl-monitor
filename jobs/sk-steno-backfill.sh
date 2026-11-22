#!/bin/bash
# Slovakia: the 9th term's plenary speeches from December 2024 to January 2026,
# BY HAND on the Mac Mini (16 November 2026). Not a feed and not scheduled (no
# plist, no workflow): a one-off from the published Hugging Face dataset
# PiotrSty/nrsr-steno-slovak (tools/sk_steno_hf.py has the why and the licence).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh sk-steno-backfill \
#     >> ~/runner/logs/sk-steno-backfill.log 2>&1 &
#
#     SK_STENO_SINCE / SK_STENO_UNTIL   the window (default 2024-12-01 .. the end)
#     SK_STENO_DRY=1                    count only, store nothing, publish nothing
#
# Downloads two files once (the parquet, 174 MB, and attribution.jsonl, 56 MB)
# into ~/runner/cache/sk-steno/ with our User-Agent, and installs pyarrow into
# ~/runner/pylib/sk-steno/ (pip --target; nothing else imports it). Then the
# raw archive is not touched (the files are the dataset's, kept in the cache)
# and the store is published.
set -eo pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Slovakia steno backfill}"
export PYTHONUNBUFFERED=1
UA="CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"
BASE="https://huggingface.co/datasets/PiotrSty/nrsr-steno-slovak/resolve/main"
CACHE="${RUNNER_HOME:-$HOME/runner}/cache/sk-steno"
PYLIB="${RUNNER_HOME:-$HOME/runner}/pylib/sk-steno"
mkdir -p "$CACHE" "$PYLIB"
for f in data/train-00000-of-00001.parquet artifacts/attribution.jsonl; do
  out="$CACHE/$(basename "$f")"
  if [ ! -s "$out" ]; then
    curl -fsSL -A "$UA" --retry 3 -o "$out.part" "$BASE/$f"
    mv "$out.part" "$out"
  fi
done
if ! PYTHONPATH="$PYLIB" python3 -c "import pyarrow" 2>/dev/null; then
  python3 -m pip install --quiet --target "$PYLIB" pyarrow
fi
rc=0
PYTHONPATH="$PYLIB" python3 tools/sk_steno_hf.py \
  --parquet "$CACHE/train-00000-of-00001.parquet" --attribution "$CACHE/attribution.jsonl" \
  ${SK_STENO_SINCE:+--since "$SK_STENO_SINCE"} ${SK_STENO_UNTIL:+--until "$SK_STENO_UNTIL"} \
  ${SK_STENO_DRY:+--dry-run} || rc=$?
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "sk-steno-hf failed (exit $rc); nothing published"
  exit "$rc"
fi
[ -z "${SK_STENO_DRY:-}" ] || exit 0
python3 tools/db_state.py --push
