#!/bin/bash
# Same-day alerts on the Mac Mini (tools/mini_run.sh alerts; run_alerts.py,
# src/alerts.py; 22 November 2026, Chris: "Build 5 and 6", "DM to me only").
# Weekdays 07:20 and 17:10 London: board bill stages in the next 7 days and
# stage moves, the next sitting day's business, urgent questions on our
# issues, new SIs under watched Acts, GOV.UK consultations just opened, and
# tier-1 consultations 14, 7, 3 or 1 days from closing. One DM to Chris per
# run, only when something is new; data/alerts/sent.json is the dedupe
# ledger, so the two slots and any rerun speak once.
#
# MINI ONLY, NO GITHUB WORKFLOW (the edition publish's precedent): a missed
# slot loses nothing, since the next run raises what is still true, and the
# 07:30 health DM says the Mini missed its slots.
#
# READS the published store read-only (sqlite mode=ro, never db.init_db) and
# never publishes one. It archives what it fetches, so it pushes the raw
# archive like the deploy tracker, in a lane of its own.
#
#     ALERTS_DATE=YYYY-MM-DD   run as if on another day
#     ALERTS_ONLY=uq,closing   some triggers only
#
# mini_run: own-lane alerts
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Same-day alerts}"
ARGS=()
[ -n "${ALERTS_DATE:-}" ] && ARGS+=(--date "$ALERTS_DATE")
[ -n "${ALERTS_ONLY:-}" ] && ARGS+=(--only "$ALERTS_ONLY")
RAW_MARK="$(mktemp)"
trap 'rm -f "$RAW_MARK"' EXIT
python3 run_alerts.py "${ARGS[@]}"
# Only the folders this run wrote to, as the deploy does: this lane's older
# copies differ from the writers' in a few files, and each side sent
# 2026-11-23 (439 MB) over the other's twice a day (11 December 2026).
RAW_NEW="$(find data/raw -type f -newer "$RAW_MARK" 2>/dev/null | cut -d/ -f3 | sort -u | paste -sd, -)"
if [ -n "$RAW_NEW" ]; then
  python3 tools/raw_state.py --push --only "$RAW_NEW"
else
  echo "raw archive: nothing new to publish"
fi
