#!/bin/bash
# The monthly pressure map on the Mac Mini (tools/mini_run.sh pressure-map,
# daily at 08:10 London). Chris, 29 November 2026: "let's make it monthly and
# just do a monthly snapshot", from a monthly Asana task.
#
# WHAT: Chris exports the two saved Iterable lists into ~/Downloads on the
# Mini (see tools/iterable_export.py). Each morning this looks there: with
# both exports, it counts supporters per seat, deletes the exports and writes
# data/seat-supporters.csv; with neither it does nothing. A swing of more than
# 20% keeps the last snapshot and DMs Chris. The Monday tracker deploy picks
# the file up.
#
# MINI ONLY, NO GITHUB WORKFLOW: the exports land here. It does not publish
# the store.
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Pressure map}"
export PYTHONUNBUFFERED=1

python3 tools/iterable_export.py
