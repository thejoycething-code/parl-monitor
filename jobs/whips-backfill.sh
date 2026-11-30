#!/bin/bash
# Fill the store's Lords whip flags (division_whip) from the archived Lords
# division payloads, on the Mac Mini, BY HAND (30 November 2026). No caller
# runs tools/annotate_whips.py on a schedule, so the flags lag the ledger
# (27 of the 159 Lords divisions on our ground were missing). It reads
# data/raw/*/division_ldetail-*.json.gz; with --fetch-missing it first fetches,
# through src/http.py, only the ledgered Lords divisions that have neither a
# flag nor an archived payload (18 on 30 November 2026). Idempotent.
#
#   cd ~ && JOB_TIMEOUT=1800 nohup ~/runner/parl-monitor/tools/mini_run.sh whips-backfill \
#     >> ~/runner/logs/whips-backfill.log 2>&1 &
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never a weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Whips backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1

rc=0
python3 tools/annotate_whips.py --fetch-missing || rc=1

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
