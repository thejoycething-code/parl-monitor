#!/bin/bash
# Mexico weekly, the Mac Mini's half: the CLOCK, not the work.
#
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
# mini_run: commit editions profiles briefs reviews
# mini_run: collect-outside-lock
#
# Run by tools/mini_run.sh mx-weekly (launchd, Saturdays 15:30 London). The
# Chamber of Deputies' hosts refuse UK addresses -- every diputados.gob.mx
# address timed out from the laptop in London on 9 October 2026, while
# GitHub's runners read them (docs/mexico-scope.md). So the Mini keeps the
# time and GitHub does the work: this asks for .github/workflows/mx-weekly.yml,
# which runs jobs/mx-collect.sh against the store (save-only locking below).
# A hand dispatch always
# runs past the workflow's mini-check gate; the stamp mini_run.sh records
# afterwards (MINI_LAST_MX_WEEKLY) makes the backup crons skip.
#
# It still asks the Chamber first, and says so if the answer ever changes:
# if the Mini can reach it, the collector could run here instead, and that
# is a decision for Christopher, not for this script.
set -eo pipefail
cd "$(dirname "$0")/.."
REPO="thejoycething-code/parl-monitor"
# Fortnightly (X9, 10 October 2026): the Mini dispatches only in an ODD ISO
# week (Guatemala takes the even ones). MX_FORCE=true overrides by hand.
week=$(date -u +%V)
if [ $((10#$week % 2)) -eq 0 ] && [ "${MX_FORCE:-}" != "true" ]; then
  echo "mx-weekly: ISO week $week is even; Mexico runs fortnightly (X9), nothing to dispatch"
  exit 0
fi
UA="CitizenGO-ParlMonitor/1.0 (contact: cjoyce@citizengo.net)"
# IN-COUNTRY ROUTE (Chris, 10 December 2026; docs/geo-routes.md): the
# Chamber's block is geographic, so with the Mexican route up (GEO_PROXY_MX,
# tools/geo_tor.sh) the Mini does the work itself: this queues
# `tools/mini_run.sh mx-collect` behind it (the store pulled and published by
# the wrapper and the job, under the writers' lock, as pe-weekly does) and
# GitHub's minutes are spared. Route down, or MX_ON_MINI=0: GitHub as before.
source tools/geo_curl.sh
if [ "${MX_ON_MINI:-1}" = 1 ] && [ -n "${MINI_JOB:-}" ] && [ -z "${GITHUB_ACTIONS:-}" ] \
   && geo_curl -fsS -m 45 -o /dev/null -A "$UA" https://gaceta.diputados.gob.mx/gp_indice.html 2>/dev/null \
   && geo_curl -fsS -m 45 -o /dev/null -A "$UA" https://sitl.diputados.gob.mx/ 2>/dev/null; then
  RUNNER="${RUNNER_HOME:-$HOME/runner}"
  mkdir -p "$RUNNER/logs"
  JOB_TIMEOUT="${MX_JOB_TIMEOUT:-5400}" nohup perl -MPOSIX -e 'POSIX::setsid(); exec(@ARGV) or die "exec: $!"' \
    bash "$PWD/tools/mini_run.sh" mx-collect >> "$RUNNER/logs/mx-collect.log" 2>&1 < /dev/null &
  echo "mx-weekly: the Chamber answers through the Mexican route; mx-collect queued on the Mini (pid $!; log $RUNNER/logs/mx-collect.log)"
  exit 0
fi
if geo_curl -sS -m 20 -o /dev/null -A "$UA" https://gaceta.diputados.gob.mx/gp_indice.html 2>/dev/null; then
  echo "mx-weekly: gaceta.diputados.gob.mx ANSWERS this host but the Mini route is off or SITL failed. Dispatching to GitHub."
else
  echo "mx-weekly: gaceta.diputados.gob.mx does not answer this host (expected from the UK); dispatching to GitHub"
fi
# A backup cron that already ran today (GitHub on time, the Mini late) has
# done the week's work: a second run would only re-read it.
TODAY="$(date -u +%Y-%m-%d)T00:00:00Z"
BUSY=$(gh api "repos/$REPO/actions/workflows/mx-weekly.yml/runs?per_page=20" \
       --jq "[.workflow_runs[]
              | select(.created_at >= \"$TODAY\")
              | select(.conclusion == \"success\" or .status == \"in_progress\" or .status == \"queued\")]
             | length" 2>/dev/null || echo 0)
# A run the gate skipped also concludes "success", so MX_FORCE (a recovery by
# hand) looks past this check.
if [ "${BUSY:-0}" -gt 0 ] && [ "${MX_FORCE:-}" != "true" ]; then
  echo "mx-weekly: $BUSY run(s) already succeeded or are running today; nothing to dispatch"
  exit 0
fi
# SAVE-ONLY LOCKING (15 November 2026: Chris, "Switch both to save-only
# locking"). tools/github_half.sh asks GitHub for the run and waits for it.
# In a collect lane (this script is marked collect-outside-lock) the Mini
# holds no lock: GitHub collects with stage_only, hands its change back as
# the artifact "half-stage", and the save merges it under the writers' lock
# for a few minutes, instead of the lock being held for the hour GitHub
# collects (the 10 October lesson: a Mini job published while GitHub
# collected, and the fortnight was lost). Run the old way (MINI_COLLECT=0),
# GitHub publishes and the Mini holds its lock meanwhile, as before.
# github_half judges the run by its pull job, not the run: a run whose gate
# skipped the work also "succeeds" (12 October 2026).
source tools/github_half.sh
rc=0
github_half mx-weekly.yml -f from_mini=true || rc=$?
if [ "$rc" -ne 0 ]; then
  echo "mx-weekly: GitHub's run did not collect (tools/github_half.sh exit $rc)" >&2
  exit 1
fi
echo "mx-weekly: GitHub's run collected"
