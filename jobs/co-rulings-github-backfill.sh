#!/bin/bash
# Colombia's Constitutional Court rulings since 2010, the Mac Mini's half: the
# CLOCK, not the work (21 December 2026).
#
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
# mini_run: collect-outside-lock
#
# The Court's Azure Application Gateway answers the Mini's address 403 (a bare
# gateway refusal, not a challenge) and GitHub's runners 200, so
# jobs/co-rulings-backfill.sh cannot read here. Chris, 21 December 2026: "Use
# github this month". This asks for .github/workflows/co-rulings-history.yml,
# which runs tools/co_rulings.py on GitHub's runner, newest first; a ruling read
# is not read again, so run it again until the run's summary says 0 still to
# read. Up to about 330 Actions minutes a run. By hand only:
#
#     JOB_TIMEOUT=21600 tools/mini_run.sh co-rulings-github-backfill
#
#     CO_GH_SECONDS  the GitHub run's clock for reading (default 18000)
#     CO_GH_SINCE    the oldest ruling read (default 2010-01-01)
set -eo pipefail
cd "$(dirname "$0")/.."
# The run takes up to five and a half hours: wait for it (one look a minute).
export GITHUB_HALF_MAX_POLLS="${GITHUB_HALF_MAX_POLLS:-360}"
source tools/github_half.sh
rc=0
github_half co-rulings-history.yml -f seconds="${CO_GH_SECONDS:-18000}" \
  -f since="${CO_GH_SINCE:-2010-01-01}" || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "co-rulings: GitHub's run did not collect (tools/github_half.sh exit $rc)" >&2
  exit 1
fi
echo "co-rulings: GitHub's run collected"
