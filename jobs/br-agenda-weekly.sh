#!/bin/bash
# Brazil's state assemblies' forward agendas on the Mac Mini (tools/mini_run.sh
# br-agenda-weekly, Saturdays 08:30 London, an hour before the Brazil weekly).
# A job of its own since 22 November 2026 (Chris: "Yes, separate job").
#
# WHY. The step ran inside br-weekly with at most five minutes, at the end of a
# job already at its hour. Six state assemblies on SAPL (Paraíba, Amazonas,
# Rondônia, Piauí, Alagoas, Acre) ask for a 60-second Crawl-delay in robots.txt,
# which is honoured, so one of them takes three to four minutes: at best one
# state a week was read, and from 21 October to 21 November Paraíba, Alagoas,
# Piauí, Rondônia, Tocantins and Acre were never read at all. Here the step has
# up to 30 minutes, enough for every state each week. The oldest-read states go
# first (src/regional_agenda.py by_staleness), so a short run still rotates.
#
# It runs before the Brazil weekly so that week's edition and countdown show
# what it read. Nothing here posts or spends. A state not read is a [gap] line
# and keeps its stored rows.
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat (tools/coverage.py PIPELINES), never the weekly's.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Brazil state agendas}"
export PYTHONUNBUFFERED=1
bash tools/regional_agenda_step.sh br "$SECONDS" 1800
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
