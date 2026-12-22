#!/bin/bash
# UK council meetings, daily on the Mac Mini (22 December 2026, Chris: "Build
# cities and councils for the UK only for now"). tools/uk_councils_pull.py
# reads every Modern.gov council in config/uk_councils.yaml for meetings in the
# last three weeks whose minutes are out and not yet read, and keeps the
# passages on our ground in uk_council_moments, which the James Bot top-three
# alerts read; then finds each meeting's recording and what was said on it
# (tools/uk_councils_video.py). Then publishes the raw archive and the store.
#
#   UKC_DAYS     look back this many days (default 21)
#   UKC_ONLY     comma list of council slugs (default all)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
# mini_run: lane-pool councils
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK councils}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
python3 tools/uk_councils_pull.py --days "${UKC_DAYS:-21}" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
# CMIS councils (Birmingham, East Suffolk, Castle Point, South Derbyshire, Midlothian; tools/uk_councils_cmis.py,
# 22 December 2026): their minutes, motions and written answers are PDFs, read the same way.
python3 tools/uk_councils_cmis.py --days "${UKC_DAYS:-21}" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
# Glasgow's .asp committee pages (tools/uk_councils_coins.py, 22 December 2026).
python3 tools/uk_councils_coins.py --days "${UKC_DAYS:-21}" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
# Councils with only web pages (Causeway Coast and Glens; tools/uk_councils_pages.py, 22 December 2026).
python3 tools/uk_councils_pages.py --days "${UKC_DAYS:-21}" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
# Suffolk County Council's own papers site (tools/uk_councils_suffolk.py, 22 December 2026).
python3 tools/uk_councils_suffolk.py --days "${UKC_DAYS:-21}" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
# Amber Valley's democracy web service (tools/uk_councils_ambervalley.py, 22 December 2026).
python3 tools/uk_councils_ambervalley.py --days "${UKC_DAYS:-21}" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
# Each meeting's recording: Public-i agenda times, YouTube captions for what was said and by whom
# (tools/uk_councils_video.py, 22 December 2026). A failure here leaves the minutes moments as they are.
python3 tools/uk_councils_video.py --days "${UKC_DAYS:-21}" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok \
  || echo "  [gap] the council video step failed; the minutes moments stand"
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
