#!/bin/bash
# US division watch: brief new House roll calls on our ground (the Mac Mini and
# GitHub's backup), then new Senate votes from the Congressional Record (a day
# late; senators named from congress-legislators, no store). With US_DIVISION_CHAMBER=senate, Senate votes from senate.gov instead
# (a hand dispatch on GitHub; senate.gov has refused the Mini since 9 October
# and GitHub since late October). Then publish the payloads it archived to
# the raw-archive release.
#
# Called by .github/workflows/us-division-watch.yml and, on the Mac Mini, by
# tools/mini_run.sh us-division-watch. One script, two callers
# (docs/mac-mini.md). The caller commits data/briefs and data/raw.json.
#
# Speaks once per division: a brief that exists is neither rewritten nor
# resent, so overlapping slots (or the Mini and a late GitHub backup) are
# harmless. The DM goes to Christopher alone (src/vote_brief.py fixes the
# recipient); on the Mini the Slack token comes from ~/runner/env.
#
#     DIVISION_SINCE=YYYY-MM-DD   look back to this date (blank = the tool's window)
#     DIVISION_FORCE=true         rewrite and resend briefs that exist
#     US_DIVISION_CHAMBER=senate  the Senate from senate.gov only (no House, no Record)
#
# mini_run: no-store   (reads and writes no store, so the Mini skips the pull)
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-US division watch}"
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
ARGS=()
[ -n "${DIVISION_SINCE:-}" ] && ARGS+=(--since "$DIVISION_SINCE")
[ "${DIVISION_FORCE:-}" = "true" ] && ARGS+=(--force)
[ "${US_DIVISION_CHAMBER:-house}" = "senate" ] && ARGS+=(--chamber senate)
python3 tools/us_division_brief.py "${ARGS[@]}"
# The Senate from the Record (6 November 2026: Chris, "Yes"). A failure here
# still publishes the raw archive, then fails the run.
SENATE_RC=0
if [ "${US_DIVISION_CHAMBER:-house}" != "senate" ]; then
  python3 tools/us_division_brief.py "${ARGS[@]}" --chamber senate --source record || SENATE_RC=$?
fi
# No pull first: a push merges the published folder beneath the local
# files, so a folder two runs archive into on the same day ends as the union.
python3 tools/raw_state.py --push
exit "$SENATE_RC"
