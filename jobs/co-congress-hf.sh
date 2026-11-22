#!/bin/bash
# Colombia: the Congress election of March 2026 (Senate and House), BY HAND
# on the Mac Mini (22 November 2026). Not a feed and not scheduled (no plist,
# no workflow): a one-off from the Hugging Face copy of the Registraduría's
# escrutinio file, ahenaor/colombia-congreso-2026-escrutinio (tools/co_congress_hf.py
# has the why, the licence and what is never read).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh co-congress-hf \
#     >> ~/runner/logs/co-congress-hf.log 2>&1 &
#
#     CO_CONGRESS_DRY=1    sum and print only, store nothing, publish nothing
#
# Downloads the copy's 70 parquet files once (136 MB, at one commit) into
# ~/runner/cache/co-congress-hf/ with our User-Agent, and installs pyarrow into
# ~/runner/pylib/co-congress-hf/ (pip --target; nothing else imports it). The
# raw archive is not touched (the files are the dataset's, kept in the cache);
# the store is published.
set -eo pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Colombia Congress results}"
export PYTHONUNBUFFERED=1
UA="CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"
REPO="ahenaor/colombia-congreso-2026-escrutinio"
REV="9816089f4428c5e7e76f8c6620e30a904ed72ea7"    # the commit read on 22 November 2026
CACHE="${RUNNER_HOME:-$HOME/runner}/cache/co-congress-hf"
PYLIB="${RUNNER_HOME:-$HOME/runner}/pylib/co-congress-hf"
mkdir -p "$CACHE" "$PYLIB"
curl -fsSL -A "$UA" --retry 3 "https://huggingface.co/api/datasets/$REPO/tree/$REV/data?recursive=true" \
  | python3 -c 'import json,sys; [print(e["path"]) for e in json.load(sys.stdin) if e.get("type") == "file" and e["path"].endswith(".parquet")]' \
  > "$CACHE/files.txt"
[ -s "$CACHE/files.txt" ] || { echo "co-congress-hf: the copy lists no parquet; nothing published"; exit 1; }
while read -r f; do
  out="$CACHE/$f"
  if [ ! -s "$out" ]; then
    mkdir -p "$(dirname "$out")"
    curl -fsSL -A "$UA" --retry 3 -o "$out.part" "https://huggingface.co/datasets/$REPO/resolve/$REV/$f"
    mv "$out.part" "$out"
    sleep 1
  fi
done < "$CACHE/files.txt"
if ! PYTHONPATH="$PYLIB" python3 -c "import pyarrow" 2>/dev/null; then
  python3 -m pip install --quiet --target "$PYLIB" pyarrow
fi
rc=0
PYTHONPATH="$PYLIB" python3 tools/co_congress_hf.py --data "$CACHE/data" ${CO_CONGRESS_DRY:+--dry-run} || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "co-congress-hf failed (exit $rc); nothing published"
  exit "$rc"
fi
[ -z "${CO_CONGRESS_DRY:-}" ] || exit 0
python3 tools/db_state.py --push
