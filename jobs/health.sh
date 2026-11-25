#!/bin/bash
# The daily health summary DM, 07:30 London (docs/mac-mini-runner.md, step 5):
# what ran in the last 24 hours on the Mini and on GitHub, what failed, what
# is running or queued, and every overdue source with new ones marked.
#
# Mac Mini only (tools/mini_run.sh health): it reads the Mini's own logs, and
# if the Mini is down the missing summary is itself the signal. It reads the
# store (for coverage). It writes one file, data/status.json, the same facts as
# data for Chris's chief-of-staff setup (tools/status_feed.py, docs/status-feed.md;
# 22 November 2026), which the Mini commits like coverage's state.
# mini_run: read-only
set -eo pipefail
cd "$(dirname "$0")/.."
# The feed first and never fatal: the DM must go whatever the feed does.
python3 tools/status_feed.py || echo "  [gap] status feed failed"
python3 tools/health_summary.py --dm
