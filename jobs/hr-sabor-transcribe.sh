#!/bin/bash
# The Croatian Sabor's sittings heard overnight (tools/hr_sabor.py nightly; src/hr_sabor.py). Chris, 6
# December 2026: "Transcribe nightly". The Sabor's own YouTube channel posts each sitting day whole with no
# captions; Whisper's multilingual "small" model hears each new one (about 50 minutes for six hours) and its
# timed words are kept in ~/runner/hr-sabor-words for 30 days, so the clip lane answers "clip <member> in
# the Sabor on <day>" at once (src/es_youtube.py, cc "hr").
#
# Every night 00:45 London. Its own lane: it neither reads nor writes the store, commits nothing (the
# transcripts live outside every clone) and never waits for the writers or the clip lane.
#
# MINI ONLY, NO GITHUB WORKFLOW: hours of Whisper would burn the free plan's minutes.
#
# Exit codes: tools/hr_sabor.py exits 3 when a sitting was left for the next night or could not be heard
# ([gap] lines); that is not a failure, so this script exits 0. Anything else is passed on.
# mini_run: own-lane hr-sabor
set -o pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Sabor transcripts}"
export PYTHONUNBUFFERED=1
rc=0
# Five hours of the six the job is given: a sitting begun is heard to its end.
python3 tools/hr_sabor.py nightly --budget-seconds 18000 || rc=$?
if [ "$rc" -eq 3 ]; then
  echo "  [gap] hr-sabor: some sittings are left for the next night"
  rc=0
fi
exit $rc
