#!/bin/bash
# Biographies for the country Politician Profiles on the Mac Mini (9 November
# 2026: Chris, "Add a Wikidata pull for other countries"; monthly, the same
# day). The 5th of each month, 15:00 London
# (ops/launchd/net.citizengo.parlmonitor.country-bios.plist), to pick up new
# members and what Wikidata has added since; no GitHub workflow. By hand any
# time, after an election or a change of members:
#
#   ~/runner/parl-monitor/tools/mini_run.sh country-bios
#   BIOS_ONLY=pl,fr BIOS_LIMIT=20 ~/runner/parl-monitor/tools/mini_run.sh country-bios
#
# Each member is matched to one Wikidata item (src/country_bios.py: the
# photo routes' own matching, never a guess), then its facts and the lead of
# its Wikipedia article are kept in data/bios-countries.json, which
# mini_run.sh commits with data/. The deploy (jobs/deploy-tracker.sh) reads
# that file and fetches nothing. Reads the store, never writes it, so it
# publishes no store and names no heartbeat. Runs here because the cloud
# sessions cannot reach Wikidata.
#
# A summary already kept is fetched again only when the member's article
# changes, so a second run is a few minutes of SPARQL and little else.
set -o pipefail
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1
args=(--countries)
[ -n "${BIOS_ONLY:-}" ] && args+=(--only "$BIOS_ONLY")
[ -n "${BIOS_LIMIT:-}" ] && args+=(--limit "$BIOS_LIMIT")
python3 tools/fetch_bios.py "${args[@]}"
