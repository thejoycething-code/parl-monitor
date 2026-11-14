#!/bin/bash
# Colombia's Senate roll calls since September 2024, read from the Gaceta
# del Congreso's plenary actas (tools/co_gaceta.py, 13 November 2026), on the
# Mac Mini: NIGHTLY at 20:45 London (ops/launchd/net.citizengo.parlmonitor.
# co-gaceta-backfill.plist), or by hand.
#
# The weekly (jobs/co-weekly.sh) only classifies the week's new issues. This
# job reads the Senate actas found (each a 15 to 130 MB download at about
# 250 KB/s from redjurista.com, 100 to 500 s), the Cámara actas' vote
# registers by OCR (tools/co_camara_ocr.py; Tesseract with spa, about a
# second a picture) and, while the backlog lasts,
# classifies the issues from September 2024 on (about 5,000, about 15 a
# minute). Measured backlog: about six hours of classifying and some hours
# of downloads, so a few nights. It resumes where it stopped (the co_gacetas
# ledger), yields the lock to any scheduled job (src/drain.py), then titles
# the new divisions from the bill registers and publishes. On a night with
# nothing owed and no new issue it exits at once and publishes nothing.
#
#   by hand: cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh co-gaceta-backfill \
#              >> ~/runner/logs/co-gaceta-backfill.log 2>&1 &
#
#     CO_GACETA_SECONDS=10800   the clock (default three hours)
#     CO_GACETA_REREAD=true     read every Senate acta already found again
#                               (after a parser fix); no new issues are lost
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Colombia Gaceta backfill}"
export PYTHONUNBUFFERED=1
rc=0
extra=""
[ "${CO_GACETA_REREAD:-}" = "true" ] && extra="--reread"
python3 tools/co_gaceta.py --quiet-exit --budget-seconds "${CO_GACETA_SECONDS:-10800}" $extra || rc=$?
if [ "$rc" -eq 10 ]; then
  echo "co-gaceta: nothing owed and no new issue; nothing to publish"
  exit 0
fi
if [ "$rc" -eq 3 ]; then
  echo "  [gap] co-gaceta recorded gaps; publishing what it stored"
  rc=0
fi
if [ "$rc" -ne 0 ]; then
  echo "co-gaceta failed (exit $rc); nothing published"
  exit "$rc"
fi
# Title and classify the new divisions from the bill registers (the Cámara
# register in one request, a few Senate POSTs; ucmr-52df is read again too).
python3 tools/co_rollcalls.py --no-bills --no-attendance --budget-seconds 900 \
  || echo "  [gap] co-rollcalls bill look-up recorded gaps; publishing anyway"
python3 tools/raw_state.py --push
python3 tools/db_state.py --push
