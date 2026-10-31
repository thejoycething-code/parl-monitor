#!/bin/bash
# Canada: the House of Commons history before our feeds, from the InsightToast
# corpus on Zenodo (record 21502545), BY HAND on the Mac Mini (31 October
# 2026: Chris, "use Zenodo to backfill Canada"). Not a feed and not scheduled.
#
#   cd ~ && JOB_TIMEOUT=7200 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     ca-zenodo-backfill >> ~/runner/logs/ca-zenodo-backfill.log 2>&1 &
#
# Step one, the survey (tools/ca_zenodo.py --survey): downloads the 8.7 GB
# archive once to ~/runner/cache/zenodo (CA_ZENODO_CACHE; resumable, md5
# checked; a rerun with it in place downloads nothing), then writes the file
# list and a few text samples of votes/, order-papers/ and journals/ to
# data/raw/ca-zenodo/ and publishes the raw archive. Nothing is stored yet:
# the parsers are written from those samples. Needs about 9 GB free.
#
#     CA_ZENODO_SAMPLES=3   text files kept per folder and parliament
set -eo pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Canada Zenodo backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull
python3 tools/ca_zenodo.py --survey --samples "${CA_ZENODO_SAMPLES:-3}"
python3 tools/raw_state.py --push
