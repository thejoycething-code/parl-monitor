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
# The site's Blob key and helper (LIVE_PUBLISH), shared with jobs/clip-requests.sh.
. tools/live_blob_env.sh
[ -n "${LIVE_PUBLISH:-}" ] || echo "  [gap] no Blob key from the site's settings: clips stay in data/live/ on the Mini"
rc=0
# Westminster and the Oireachtas side by side (1 December 2026): each exits at
# once when nothing is flagged for it today (config/debate_watch.yaml for
# Westminster, config/live-clip.yaml ie.watches for the Dail and Seanad).
python3 tools/live_clip.py watch --wait & uk=$!
python3 tools/live_clip.py watch --parliament ie --wait & ie=$!
wait $uk || rc=1
wait $ie || rc=1
python3 tools/live_clip.py purge || true
exit $rc
