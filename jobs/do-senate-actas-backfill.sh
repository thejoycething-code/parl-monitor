#!/bin/bash
# The Dominican Senate's actas read again by a newer parser, on the Mac Mini,
# BY HAND (11 December 2026): tools/do_senate_actas.py with 75 minutes.
# 13 December 2026: parser 4 reads the 104 actas of August 2020 to March 2022,
# about half a minute each, and the few incomplete later ones again.
# Parser 3 finds votes the older ones missed, so all 262 actas are read once
# more; the weekly's ten minutes would take weeks over it. Run it when no
# do-senate-boards run is going: that one re-stores actas from its own copy.
# Exit 3 means actas remain or gaps; what was read is saved.
#
#   cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     do-senate-actas-backfill >> ~/runner/logs/do-senate-actas-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c).
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Dominican Senate actas backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/do_senate_actas.py --budget-seconds 4500 || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] do-senate-actas: actas remain or gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The boards already read, matched again to the votes just stored. Nothing is
# downloaded (--apply-only).
r=0
python3 tools/do_senate_boards.py --apply-only || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
