#!/bin/bash
# Ireland's court rulings and employment decisions re-sifted, offline (24
# December 2026): tools/country_courts.py ie --reclassify (src/courts.IE_WEAK)
# and tools/ie_wrc.py --regate (its DROP terms). The Friday ie-weekly does the
# same before its courts step; this is the hand-run between weeklies.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ie-courts-regate >> ~/runner/logs/ie-courts-regate.log 2>&1 &
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-IE courts re-sift}"
python3 tools/country_courts.py ie --reclassify
python3 tools/ie_wrc.py --regate
python3 tools/db_state.py --push
