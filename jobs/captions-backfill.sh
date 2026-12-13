#!/bin/bash
# Broadcast captions, BY HAND on the Mac Mini (13 December 2026): the provisional record of sitting days whose
# written record can't be read, from each chamber's own YouTube channel, for a window the weeklies' three-week
# look-back doesn't reach or before their next run: Hungary (tools/hu_captions.py), Portugal and Yukon
# (tools/caption_record.py). YouTube only; never the chambers' sites. Safe to rerun (upserts).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh captions-backfill \
#     >> ~/runner/logs/captions-backfill.log 2>&1 &
#
#     CAPTIONS_SINCE   first day (default 2026-11-01)
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Captions backfill}"
export PYTHONUNBUFFERED=1
SINCE="${CAPTIONS_SINCE:-2026-11-01}"
python3 tools/hu_captions.py --since "$SINCE" --budget-seconds 1800 \
  || echo "  [gap] hu-captions recorded gaps or failed"
python3 tools/caption_record.py --cc pt --since "$SINCE" --budget-seconds 1800 \
  || echo "  [gap] pt-captions recorded gaps or failed"
python3 tools/caption_record.py --cc ca-yt --since "$SINCE" --budget-seconds 900 \
  || echo "  [gap] ca-yt captions recorded gaps or failed"
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
