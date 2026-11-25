#!/bin/bash
# The weekly pressure map on the Mac Mini (tools/mini_run.sh pressure-map,
# Saturdays 07:40 London). Chris, 22 November 2026: refresh supporters per
# seat from Iterable every week with no clicks from him.
#
# WHAT: tools/iterable_export.py opens Iterable in the job's own Chrome profile
# (~/runner/iterable-profile, signed in by Chris with --sign-in), exports the
# saved EN_GB dynamic list (ITERABLE_LIST_ID in ~/runner/settings) with only
# email and geolocations, counts supporters per seat, deletes the export, and
# writes data/seat-supporters.csv. A swing of more than 20% keeps last week's
# map and DMs Chris. The Monday tracker deploy picks the file up.
#
# MINI ONLY, NO GITHUB WORKFLOW: the signed-in profile lives here. It does not
# publish the store. Signed out: exit 3 from the tool, which has already DMed
# Chris to sign in again; nothing changes, and the job counts it a gap.
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Pressure map}"
export PYTHONUNBUFFERED=1
# mini_run sources ~/runner/env without exporting it and runs this job as a
# child, so the list IDs never arrive: read them here (23 November 2026).
for v in ITERABLE_LIST_ID ITERABLE_MARKETABLE_LIST_ID; do
  if [ -z "${!v:-}" ] && [ -f "${RUNNER:-$HOME/runner}/env" ]; then
    val=$(sed -n "s/^$v=//p" "${RUNNER:-$HOME/runner}/env" | tail -n 1)
    [ -n "$val" ] && export "$v=$val"
  fi
done

python3 tools/iterable_export.py
rc=$?
if [ "$rc" -eq 3 ]; then
  echo "  [gap] Iterable signed out: map unchanged"
  exit 0
fi
exit $rc
