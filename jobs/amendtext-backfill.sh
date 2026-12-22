#!/bin/bash
# Amendment text backlog (16 October 2026, tools/amendment_text.py), BY HAND on
# the Mac Mini. Not a feed and not scheduled (no plist, no workflow): each
# country's weekly reads the amendment, motion or order-of-the-day texts of NEW
# votes within its budget, but the stored backlog would take weeks that way
# (measured on the laptop, 16 October 2026: Netherlands about 24,500 zaken at
# 0.6 s each, four hours; France about 7,400 scrutins, an hour or two by HTTP
# Range; Italy about 11,000 Camera votes, 20 minutes; Germany 635 polls, 5
# minutes). Each run reads for what the hour leaves and stops; a vote is read
# once, so rerun it until every country says nothing is left for later, never
# while a country weekly runs (mini_run.sh's lock keeps them apart anyway).
#
#   cd ~ && AMENDTEXT_CC="nl fr" nohup ~/runner/parl-monitor/tools/mini_run.sh amendtext-backfill \
#     >> ~/runner/logs/amendtext-backfill.log 2>&1 &
#
#     AMENDTEXT_CC="..."   the countries, in order (default: nl fr it de pt es ca
#                          ie au us; the last four added 19 October 2026: Canada's
#                          1,729 Commons and Senate votes at about 2 s each, an
#                          hour; Ireland, Australia and the US minutes)
#                          Hungary (hu) runs only from the Mini (its PDFs answer the
#                          Mini's address, a CAPTCHA elsewhere); since 20 December
#                          2026 every country reads the votes on our ground first
#     AMENDTEXT_GROUND_FIRST=1  votes on our ground first, misses included (after a reader fix)
#     AMENDTEXT_SECONDS=N  seconds at most for each country (default 3300);
#                          keep JOB_TIMEOUT above it (11 December 2026: 30,106
#                          Dutch and 24,588 Swiss votes were still unread)
#
# Then the raw archive and the store are published, with every gated match
# applied to its vote (the weekly's step does the same each week).
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weeklies' (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Amendment text backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
# Slovak floor amendments after SloPal's end (src/amendtext_sk_floor.py): the
# Mini's copy of the NR SR stenographic record (jobs/sk-steno-backfill.sh).
SK_STENO_DIR="${RUNNER_HOME:-$HOME/runner}"
if [ -s "$SK_STENO_DIR/cache/sk-steno/train-00000-of-00001.parquet" ]; then
  export SK_STENO_PARQUET="$SK_STENO_DIR/cache/sk-steno/train-00000-of-00001.parquet"
  export SK_STENO_PYLIB="$SK_STENO_DIR/pylib/sk-steno"      # pyarrow, for that read only
fi
# Spain's scanned budget amendment volumes (src/amendtext_es.py, 22 December
# 2026): OCRed once with Tesseract (spa) and kept here for the next vote.
export ES_PGE_OCR_DIR="${ES_PGE_OCR_DIR:-$SK_STENO_DIR/cache/es-pge-ocr}"
rc=0
for cc in ${AMENDTEXT_CC:-nl fr it de pt es ca ie au us}; do
  r=0
  python3 tools/amendment_text.py --cc "$cc" ${AMENDTEXT_GROUND_FIRST:+--ground-first} \
    --budget-seconds "$(bash tools/collector_budget.sh "${AMENDTEXT_SECONDS:-3300}" "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] amendment text for $cc failed (exit $r)"
    rc=1
  fi
done
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
