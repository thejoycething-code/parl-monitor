#!/bin/bash
# Debate and evidence packs over past days, BY HAND on the Mac Mini (17 December 2026; Chris: "Back date to 14
# and other dates over the past three months"). tools/pack_backfill.py: every flagged sitting, every Hansard
# section whose title earns an area, and every committee evidence session whose committee's name earns one, that
# has no pack yet. Writes data/packs/ (mini_run commits it) and the raw archive. No paid AI. Safe to rerun.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh pack-backfill \
#     >> ~/runner/logs/pack-backfill.log 2>&1 &
#
#     PACKS_SINCE   first day (default 2026-09-14)
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Pack backfill}"
export PYTHONUNBUFFERED=1
python3 tools/pack_backfill.py --since "${PACKS_SINCE:-2026-09-14}" || echo "  [gap] the pack backfill failed part-way"
python3 tools/raw_state.py --push
