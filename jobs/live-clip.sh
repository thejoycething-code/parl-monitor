#!/bin/bash
# Live clips on the Mac Mini (tools/mini_run.sh live-clip; tools/live_clip.py;
# docs/live-clip.md). Chris, 28 November 2026: "live post parliamentary
# debates ... clip and post speeches as soon as they happen".
#
# Weekdays 09:15 London. Exits at once when config/debate_watch.yaml flags
# nothing for today. Otherwise it waits for the sitting to appear on
# parliamentlive.tv, listens to the live stream minute by minute (Whisper on
# the CPU, no paid AI), cuts each on-topic passage as soon as it is spoken
# and puts it on the staff site's Key debate today page to download (Chris,
# 29 November 2026: not Slack, no new keys). Stops at config/live-clip.yaml
# `until` or when the stream falls silent.
#
# THE SITE. Clips and the page's state go into the site's own private Blob
# store (tools/live_publish.mjs). Its key comes from the site's settings with
# the Vercel token the deploy already uses (~/runner/env), as the deploy's
# pack-inputs pull does; it stays in this job's files and is never printed.
#
# READS the store and never writes it: no store publish. Its footage and
# transcripts live in data/live/ (gitignored, on the SSD with the rest of
# ~/runner). Its own lane, so a day of listening never holds the writers' lock.
#
# MINI ONLY, NO GITHUB WORKFLOW: the stream is live, a missed day cannot be
# caught up, and a GitHub runner would burn the free plan's minutes.
# mini_run: own-lane live-clip
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Live clips}"
export PYTHONUNBUFFERED=1
# The site's project, as jobs/deploy-tracker.sh names it (not secrets).
VERCEL_CLI="${VERCEL_CLI:-vercel@65.8.0}"
export VERCEL_ORG_ID="${VERCEL_ORG_ID:-team_rpnwoDBcJ5Wz1K5P8UCTGY2k}"
export VERCEL_PROJECT_ID="${VERCEL_PROJECT_ID:-prj_S8GXaZdccVrPLzoXQdWaiq1MyZGr}"
WORK=$(mktemp -d)
trap 'rm -rf "$WORK"' EXIT
if [ -n "${VERCEL_TOKEN:-}" ] && command -v npx >/dev/null 2>&1; then
  npx --yes "$VERCEL_CLI" env pull "$WORK/site.env" --environment=production --yes \
    --token "$VERCEL_TOKEN" >/dev/null 2>&1
  BLOB_READ_WRITE_TOKEN=$(grep '^BLOB_READ_WRITE_TOKEN=' "$WORK/site.env" 2>/dev/null | cut -d= -f2- | tr -d '"')
  rm -f "$WORK/site.env"
  if [ -n "$BLOB_READ_WRITE_TOKEN" ]; then
    export BLOB_READ_WRITE_TOKEN
    mkdir -p "$WORK/blobjs" && npm i --prefix "$WORK/blobjs" --no-save --silent @vercel/blob@2.8.0 >/dev/null 2>&1 \
      && cp tools/live_publish.mjs "$WORK/blobjs/" && export LIVE_PUBLISH="$WORK/blobjs/live_publish.mjs"
  fi
fi
[ -n "${LIVE_PUBLISH:-}" ] || echo "  [gap] no Blob key from the site's settings: clips stay in data/live/ on the Mini"
rc=0
python3 tools/live_clip.py watch --wait || rc=1
python3 tools/live_clip.py purge || true
exit $rc
