#!/bin/bash
# Member photos on the Mac Mini (tools/mini_run.sh member-photos, Tuesdays
# 14:10 London): each edition's sitting members' official portraits, only
# what is due, into the raw archive (data/raw/member-photos/) and the
# manifests (data/member-photos/<cc>.json, committed by mini_run.sh with
# data/); then the raw archive. src/member_photos.py says what, from where,
# under which licence, and which chambers are held and why.
#
# Called by .github/workflows/member-photos.yml too (the backup; one script,
# two callers, so the two cannot drift). Reads the store, never writes it:
# it never publishes the store, and mini_run.sh's check that a changed store
# was published stays quiet because the store is opened read-only.
#
# The deploy (jobs/deploy-tracker.sh) packs what is here into
# ONE file per country (partner_site/member-photos/<cc>.json) after pulling
# the raw archive, so the site's file count barely moves.
#
# Exit codes. tools/member_photos.py exits 3 when it stored photos but left
# members for next week or met a refusal ([gap] lines say which); that run
# is still published and this script exits 0. Anything else is passed on
# after the archive is published, so what was fetched is never lost.
set -o pipefail
cd "$(dirname "$0")/.."
export PYTHONUNBUFFERED=1
# RAW_PULL_ARGS narrows the pull on a GitHub runner, where the whole
# archive outgrows the disk; its workflow sets it (24 October 2026: Chris,
# "Apply all these fixes"). Unset on the Mac Mini, which keeps the archive
# and pulls it all.
python3 tools/raw_state.py --pull ${RAW_PULL_ARGS:-} || exit 1

rc=0
# The time budget is what the hour leaves after the raw publish (one tar of
# a few tens of MB) and the commit: collector_budget.sh keeps 25 minutes for
# a store publish this job does not make, so the fetch gets up to 35.
python3 tools/member_photos.py fetch --budget-seconds "$(bash tools/collector_budget.sh 2100 "$SECONDS")" || rc=$?
if [ "$rc" -eq 3 ]; then
  echo "  [gap] member-photos: some members were left or refused; the next run picks them up"
  rc=0
fi

# The archive, always: a thumbnail fetched is a thumbnail kept.
python3 tools/raw_state.py --push || rc=1
exit $rc
