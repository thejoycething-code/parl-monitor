#!/bin/bash
# Clips staff ask for on the Key debate today page (tools/live_clip.py serve;
# docs/live-clip.md). Chris, 29 November 2026: "add the ability to play the
# full video ... to download custom clips and offer social media cuts for
# each", and "Make it so people can cut speeches and video from parliament tv
# after we've deleted local copies."
#
# Every day 07:30 London until 23:30: every half minute one cheap read of the
# page's request stamp; when someone has asked, the Mini cuts the clip in every
# format (from its own recording of the sitting when it has one, else fetched
# from Parliament TV's archive) and puts it on the page.
#
# READS the store and never writes it: no store publish. Its own lane, beside
# the live listener.
#
# MINI ONLY, NO GITHUB WORKFLOW: someone is waiting on each clip, and a GitHub
# runner would burn the free plan's minutes.
# mini_run: own-lane clip-requests
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Clip requests}"
export PYTHONUNBUFFERED=1
# The site's Blob key and helper (LIVE_PUBLISH), shared with jobs/live-clip.sh.
. tools/live_blob_env.sh
[ -n "${LIVE_PUBLISH:-}" ] || { echo "  [gap] no Blob key from the site's settings: no clip requests can be read"; exit 1; }
# Started again when it stops before its time (17 December 2026: stopped at 11:49 when the lane was updated, it
# stayed down until the next morning, and a Slack tag at 16:49 went unanswered). `serve` ends with 0 at 23:30;
# anything else (killed, crashed) is restarted, a few times at most, so a fault can't loop all evening.
tries=0
until python3 tools/live_clip.py serve; do
  code=$?
  tries=$((tries + 1))
  if [ "$tries" -gt "${CLIP_SERVE_RESTARTS:-12}" ]; then
    echo "  serve stopped $tries times (last exit $code): giving up"
    exit "$code"
  fi
  echo "  serve stopped (exit $code): starting again ($tries)"
  sleep "${CLIP_SERVE_PAUSE:-15}"
done
