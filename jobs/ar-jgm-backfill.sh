#!/bin/bash
# The Jefe de Gabinete's written answers to Congress, informes 77 (2010) to the
# newest, on the Mac Mini, BY HAND (15 December 2026, gaps push under Chris's
# "keep working ... on closing gaps"): tools/ar_jgm_informes.py --backfill reads
# the Jefatura's own list (its public sheet, PDFs on www.argentina.gob.ar; not an
# hcdn host, --no-hcdn) and every informe this reader has not read, newest first,
# 10 s apart. Each informe read is marked in ar_reads (jgm-informe/<n>), so a run
# cut short resumes where it stopped. Exit 3 is gaps.
#
#   cd ~ && JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ar-jgm-backfill >> ~/runner/logs/ar-jgm-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Argentina JGM informes backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/ar_jgm_informes.py --backfill --no-hcdn --max "${AR_JGM_MAX:-80}" \
  --budget-seconds "${AR_JGM_BUDGET:-12000}" || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] ar-jgm-informes recorded gaps; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
