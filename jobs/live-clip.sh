#!/bin/bash
# Live clips on the Mac Mini (tools/mini_run.sh live-clip; tools/live_clip.py;
# docs/live-clip.md). Chris, 28 November 2026: "live post parliamentary
# debates ... clip and post speeches as soon as they happen".
#
# Weekdays 09:15 London. Exits at once when config/debate_watch.yaml flags
# nothing for today. Otherwise it waits for the sitting to appear on
# parliamentlive.tv, listens to the live stream minute by minute (Whisper on
# the CPU, no paid AI), cuts each on-topic passage as soon as it is spoken
# and posts it to Slack for a tick. Stops at config/live-clip.yaml `until`
# or when the stream falls silent, then reads the last ticks.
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
rc=0
python3 tools/live_clip.py watch --wait || rc=1
python3 tools/live_clip.py approvals || true
python3 tools/live_clip.py purge || true
exit $rc
