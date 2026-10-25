#!/bin/bash
# EU same-day second pass on the Mac Mini (tools/mini_run.sh eu-second-pass,
# Saturdays 17:00 London, six hours after the EU weekly's 11:00 slot).
#
# 25 October 2026 (Chris, "Add a same-day second pass for the EU"): on Saturday
# 24 October data.europarl.europa.eu answered its robots.txt with HTTP 429, so
# the guard skipped the host for that run and 527 amendment texts went unread;
# the declarations API answered HTTP 500 and took the intergroups with it
# (#477). Within a run nothing is retried (a refused host is not asked again);
# this pass asks once more, hours later, and only when the morning run was
# refused.
#
# WHEN IT RUNS ANYTHING: only if today's EU weekly log (logs/eu-weekly.last,
# written by mini_run.sh) records a refusal or a failed read:
# RobotsRefused / "host skipped this run", HTTP 429 or 5xx, "fetch failed
# after", or a member-intel gap. Otherwise (or when the weekly did not run
# today) it exits 0 without a request.
#
# WHAT IT RE-RUNS: the three EU reads a refusal can empty, all idempotent and
# cached (texts and answers already read are not asked for again):
# tools/amendment_text.py --cc eu, tools/pq_answers.py --cc eu and
# tools/member_intel.py eu; then the MEP profiles from the store. No edition, no
# DM, no vote briefs: the morning run sent those.
#
# mini_run: commit profiles
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-EU second pass}"
export PYTHONUNBUFFERED=1

LOG="${EU_SECOND_PASS_LOG:-$HOME/runner/logs/eu-weekly.last}"
REFUSED='RobotsRefused|host skipped this run|HTTP (429|5[0-9][0-9])|fetch failed after|\[gap\] member-intel'

today="$(date +%F)"
if [ ! -f "$LOG" ] || [ "$(date -r "$LOG" +%F)" != "$today" ]; then
  echo "eu-second-pass: no EU weekly log from today ($LOG); nothing to retry"
  exit 0
fi
if ! grep -Eq "$REFUSED" "$LOG"; then
  echo "eu-second-pass: the morning EU run was not refused; nothing to retry"
  exit 0
fi
echo "eu-second-pass: the morning EU run was refused or failed a read:"
grep -E "$REFUSED" "$LOG" | head -5 | sed 's/^/  /'
[ -n "${EU_SECOND_PASS_DRY:-}" ] && { echo "eu-second-pass: dry run, stopping here"; exit 0; }

python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/amendment_text.py --cc eu --budget-seconds 600 || [ $? -eq 3 ] \
  || echo "  [gap] amendment texts: second pass failed for eu; next Saturday retries"
python3 tools/pq_answers.py --cc eu --budget-seconds 300 || [ $? -eq 3 ] \
  || echo "  [gap] pq answers: second pass failed for eu; next Saturday retries"
python3 tools/member_intel.py eu \
  || echo "  [gap] member-intel: eu not fully read on the second pass; last rows kept"
python3 tools/member_profiles.py eu \
  || echo "  [gap] member-profiles: the EU profiles failed to render; the store is still published"

python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
