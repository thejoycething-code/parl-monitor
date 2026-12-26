#!/bin/bash
# The articles of the bills Italian votes name, from the Senate's prints in
# its AkomaNtosoBulkData repository, on the Mac Mini, BY HAND (25 December
# 2026): tools/it_article_texts.py (src/it_article_texts.py says why). GitHub's
# anonymous API allows 60 requests an hour and the reader asks at most 40 a
# run, so a rerun an hour later goes on from where it stopped.
#
#   cd ~ && nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     it-article-texts-backfill >> ~/runner/logs/it-article-texts-backfill.log 2>&1 &
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Italy article texts}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/it_article_texts.py ${IT_ARTICLES_UNCLEAR_ONLY:+--unclear-only} || r=$?
# Exit 3: votes left without a print are gaps, said in the log; not a failure.
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then rc=1; fi
# 26 December 2026: Camera 16th-legislature votes read from the Camera's own committee print
python3 tools/it_camera_texts.py || rc=1
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
