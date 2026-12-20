#!/bin/bash
# Mexico: the SENATE's roll calls from Gobernación's SIL (tools/mx_senate.py,
# 25 November 2026: Chris, "keep looking for alternates"), BY HAND on the Mac
# Mini. sil.gobernacion.gob.mx answers UK addresses; the Senate's own site
# refuses us everywhere. Nightly at 23:30 London since 5 December 2026, and
# at 05:30, 11:30, 17:30 and 23:30 since 6 December (SIL stops a run after
# about 100 requests), every two hours since 8 December (the block clears
# within two hours; ops/launchd/net.citizengo.parlmonitor.mx-senate-backfill.plist;
# Chris: "Do 1, 2 and 4"); still runnable by hand:
#
#   cd ~ && MX_SENATE_LEGS="66 65 64 63 62 61" JOB_TIMEOUT=14400 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh mx-senate-backfill \
#     >> ~/runner/logs/mx-senate-backfill.log 2>&1 &
#
#     MX_SENATE_LEGS      legislatures, newest first (default all six, 61-66)
#     MX_SENATE_SECONDS   the reader's clock (default 10800); what is left
#                         stays owed (mx_sen_reads) for the next run
#     MX_SENATE_REPLAY    1: first store senators' proposiciones from every
#                         archived session page (offline)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# Its own lane (lane-senate-1): never waits behind a four-hour backfill.
# mini_run: lane-pool senate
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Mexico Senate backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
# Areas for every stored vote, offline, from SIL's titles (a taxonomy-es change
# reaches the old votes too; 5 December 2026).
python3 tools/mx_senate.py --reclassify || exit 1
# MX_SENATE_REPLAY=1 (18 December 2026): senators' proposiciones from every
# session page already archived (no request to SIL); new sessions store theirs
# as they are read. Since 20 December it also notes the asuntos voted on first
# reading (and ratifications) in those pages, which every run then asks. The --pull above already holds the whole archive on the Mini.
if [ "${MX_SENATE_REPLAY:-0}" = 1 ]; then
  python3 tools/mx_senate.py --replay-raw || exit 1
fi
rc=0
python3 tools/mx_senate.py --legislatures ${MX_SENATE_LEGS:-66 65 64 63 62 61} \
  --budget-seconds "${MX_SENATE_SECONDS:-10800}"
case $? in
  0) ;;
  3) echo "  [gap] mx-senate recorded gaps (gaps table, lines above); publishing what it stored. Not a failure." ;;
  *) rc=1 ;;
esac
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
