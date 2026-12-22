#!/bin/bash
# UK council meetings history, BY HAND on the Mac Mini (22 December 2026).
# The daily reader (tools/uk_councils_pull.py) over a longer window, a quarter
# at a time so each save is small. Re-reading is safe: meetings already read
# are skipped, moments are keyed on meeting, item and passage.
#
#   cd ~ && UKC_FROM=2024-01-01 UKC_TO=2026-11-30 JOB_TIMEOUT=21600 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh uk-councils-backfill \
#     >> ~/runner/logs/uk-councils-backfill.log 2>&1 &
#
# With UKC_VIDEO=1 it reads only the recordings of meetings since UKC_FROM that have moments (UKC_VIDEO_ALL=1:
# every webcast meeting too; UKC_VIDEO_RETRY=1: again where no recording was found).
#
# mini_run: collect-outside-lock
# mini_run: lane-pool councilsback
set -o pipefail
cd "$(dirname "$0")/.."
# UKC_QUARTER_S: time kept back for one more quarter (default 6000 s).
# Its own heartbeat, never the daily's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-UK councils backfill}"
export PYTHONUNBUFFERED=1
python3 tools/raw_state.py --pull || exit 1
from="${UKC_FROM:-2024-01-01}"
to="${UKC_TO:-$(date +%Y-%m-%d)}"
rc=0
# UKC_VIDEO=1: the recordings only (tools/uk_councils_video.py) for meetings since UKC_FROM that have moments on
# our ground, newest first, stopping half an hour short of mini_run's limit so what it read is saved; the next
# run carries on with the meetings not yet looked at.
if [ "${UKC_VIDEO:-0}" = 1 ]; then
  budget=$(( ${JOB_DEADLINE:-$(( $(date +%s) + 21600 ))} - $(date +%s) - 1800 ))
  [ "$budget" -lt 60 ] && budget=60
  # UKC_VIDEO_ALL=1: webcast meetings without moments too (their captions find what the minutes left out)
  python3 tools/uk_councils_video.py --from "$from" $( [ "${UKC_VIDEO_ALL:-0}" = 1 ] || echo --moments-only ) $( [ "${UKC_VIDEO_RETRY:-0}" = 1 ] && echo --retry-none ) --limit 100000 --budget-seconds "$budget" \
    ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
  python3 tools/raw_state.py --push || rc=1
  python3 tools/db_state.py --push || rc=1
  exit $rc
fi
# The other platforms first (quick; their own calendars are walked back once). CMIS councils (Birmingham and others, tools/uk_councils_cmis.py): one pass, the calendar walked back month by month.
python3 tools/uk_councils_cmis.py --from "$from" --to "$to" ${UKC_ONLY:+--only "$UKC_ONLY"} --budget-seconds 14400 \
  --gaps-ok || rc=1
python3 tools/uk_councils_coins.py --from "$from" --to "$to" ${UKC_ONLY:+--only "$UKC_ONLY"} --budget-seconds 14400 \
  --gaps-ok || rc=1
python3 tools/uk_councils_pages.py --from "$from" --to "$to" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
python3 tools/uk_councils_ambervalley.py --from "$from" --to "$to" ${UKC_ONLY:+--only "$UKC_ONLY"} --budget-seconds 7200 \
  --gaps-ok || rc=1
start="$from"
while [[ "$start" < "$to" || "$start" == "$to" ]]; do
  # Stop a quarter short of mini_run's limit (a quarter of all Modern.gov councils takes about 80 minutes,
  # 22 December 2026), so the run ends cleanly and what it read is saved; the next run starts where it says.
  if [ -n "${JOB_DEADLINE:-}" ] && [ $(( $(date +%s) + ${UKC_QUARTER_S:-6000} )) -gt "$JOB_DEADLINE" ]; then
    echo "  [gap] uk-councils backfill: stopped before $start for time; carry on with UKC_FROM=$start"
    break
  fi
  end=$(python3 -c "import datetime as d,sys;s=d.date.fromisoformat(sys.argv[1]);e=min(d.date(s.year+(s.month+2)//12,(s.month+2)%12+1,1)-d.timedelta(days=1),d.date.fromisoformat(sys.argv[2]));print(e)" "$start" "$to")
  python3 tools/uk_councils_pull.py --from "$start" --to "$end" ${UKC_ONLY:+--only "$UKC_ONLY"} --gaps-ok || rc=1
  start=$(python3 -c "import datetime as d,sys;print(d.date.fromisoformat(sys.argv[1])+d.timedelta(days=1))" "$end")
done
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
