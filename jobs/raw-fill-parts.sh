#!/bin/bash
# Publish raw archive parts the release lost (tools/raw_state.py --fill-parts;
# 11 December 2026), on the Mac Mini, by hand, in the writers' lane, whose copy
# holds the folders whole:
#
#     FOLDERS=2026-11-26,2026-12-07 tools/mini_run.sh raw-fill-parts
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Raw archive parts}"
[ -n "${FOLDERS:-}" ] || { echo "FOLDERS=YYYY-MM-DD,... is needed"; exit 2; }
python3 tools/raw_state.py --fill-parts "$FOLDERS"
