#!/bin/bash
# Senedd committee speeches of 2010 to November 2017 (18 December 2026,
# thread "Fill all remaining UK gaps"), BY HAND on the Mac Mini. The Record
# holds committee contributions only from 22 Nov 2017; earlier transcripts
# were PDFs on senedd.assembly.wales, read here from Wayback copies by
# tools/sd_committee_pdfs.py. Re-running reads only documents not yet read
# (sd_committee_pdf_reads).
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh sd-committee-pdfs-backfill \
#     >> ~/runner/logs/sd-committee-pdfs-backfill.log 2>&1 &
#
#     SD_PDFS_SECONDS   time budget (default 18000)
#     SD_PDFS_REDO=1    re-read documents already read (after a reader fix)
#     SD_PDFS_CACHE     folder that keeps each PDF for re-reads (default ~/runner/sd-committee-pdfs)
#     SD_PDFS_CDX       comma list of saved CDX listing files (default: ask the Wayback index)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish. Every
# fetch is archive=False, so the raw archive is neither pulled nor pushed.
# mini_run: collect-outside-lock
# mini_run: lane-pool sdpdfs
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Senedd committee PDFs backfill}"
export PYTHONUNBUFFERED=1
export SD_PDFS_CACHE="${SD_PDFS_CACHE:-$HOME/runner/sd-committee-pdfs}"
rc=0
cdx=()
IFS=',' read -ra files <<< "${SD_PDFS_CDX:-}"
for f in "${files[@]}"; do [ -n "$f" ] && cdx+=(--cdx-file "$f"); done
python3 tools/sd_committee_pdfs.py "${cdx[@]}" --budget-seconds "${SD_PDFS_SECONDS:-18000}" --gaps-ok || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
