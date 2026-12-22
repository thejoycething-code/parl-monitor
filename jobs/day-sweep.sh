#!/bin/bash
# Day sweep: sweep Hansard for the sitting days not yet swept, DM the day's
# debates on our issues, then publish the raw archive and the store.
#
# Called by .github/workflows/day-sweep.yml and, on the Mac Mini, by
# tools/mini_run.sh day-sweep. One script, two callers
# (docs/mac-mini-runner.md). Both fetch the store first; the caller commits
# the sidecars.
#
#     DAY_SWEEP_SINCE=YYYY-MM-DD  first day to consider (default 3 days ago)
#     DAY_SWEEP_RADAR_ONLY=true   find the debates, write no ledger rows
#     DAY_SWEEP_SLOT=morning      also drip the Supreme Court backfill. Unset,
#                                 a run before noon London counts as morning
#                                 (the Mini runs only at its slots); the
#                                 workflow sets it from the cron that fired.
#     DAY_SWEEP_LOGS=<dir>        where sweep.log and ca-courts.log go (/tmp)
#
# Whatever the sweep completed IS published, even if it failed part-way:
# every write is an upsert, so a re-run completes the job.
set -o pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mac Mini there is no GITHUB_WORKFLOW, so name it, or
# tools/coverage.py would see this pipeline stop the day GitHub's backup skips.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Day sweep}"
LOGS="${DAY_SWEEP_LOGS:-/tmp}"
SLOT="${DAY_SWEEP_SLOT:-$( [ "$(TZ=Europe/London date +%H)" -lt 12 ] && echo morning || echo evening )}"

# RAW_PULL_ARGS narrows the pull on a GitHub runner, where the whole
# archive outgrows the disk; its workflow sets it (24 October 2026: Chris,
# "Apply all these fixes"). Unset on the Mac Mini, which keeps the archive
# and pulls it all.
python3 tools/raw_state.py --pull ${RAW_PULL_ARGS:-} || exit 1

ARGS=()
[ -n "${DAY_SWEEP_SINCE:-}" ] && ARGS+=(--since "$DAY_SWEEP_SINCE")
python3 tools/day_sweep.py "${ARGS[@]}" --dry-run | tee "$LOGS/pending.log"
[ "${DAY_SWEEP_RADAR_ONLY:-}" = "true" ] && ARGS+=(--radar-only)
python3 tools/day_sweep.py --dm "${ARGS[@]}" 2>&1 | tee "$LOGS/sweep.log"
rc=$?

# E-petitions on our issues near 100,000 (tools/petition_watch.py; 22 November
# 2026, Chris: "Build 3"): a DM the morning one is on course or crosses.
if [ "$SLOT" = morning ]; then
  python3 tools/petition_watch.py || echo "  [gap] the petition watch failed"
fi

# A pack for every flagged sitting, chamber or not (tools/pack_watches.py; 17
# December 2026, Chris's Asana task): committee evidence sessions once their
# transcript is out, Westminster Hall, statements, urgent questions, Grand
# Committee and bill committees from Hansard. Writes data/packs/ only.
python3 tools/pack_watches.py 2>&1 | tee "$LOGS/packs.log" || echo "  [gap] the pack sweep failed"

# Top three moments after each committee or council meeting, from James Bot
# (tools/sitting_alerts.py; Chris, 22 December 2026). Committees first: each
# run (the Mini runs this at 08:00 London on weekdays only) reads new
# Westminster evidence transcripts and Oireachtas committee records (both
# incremental: what was read is skipped), then the
# free session judge scores the moments with each country's own words
# (config/newsworthy/), then the alerts go out, at most three a sitting. With
# no channel in config/sitting-alerts.yaml they are only previewed
# (data/alerts/sitting-preview/). Writes data/alerts/ and the store's
# committee rows only.
if true; then
  python3 tools/uk_oral_evidence.py --days 21 --budget-seconds 900 --gaps-ok 2>&1 | tee "$LOGS/oral-evidence.log" \
    || echo "  [gap] the evidence transcripts failed"
  python3 tools/ie_debates.py --budget-seconds 600 2>&1 | tee "$LOGS/ie-debates.log" \
    || echo "  [gap] the Oireachtas committee records failed"
fi
if command -v claude >/dev/null 2>&1; then
  tools/session_judge.sh tools/sitting_alerts.py 60 20 2>&1 | tee "$LOGS/sitting-judge.log" \
    || echo "  [gap] the sitting alerts judge failed; alerts rank without it"
fi
python3 tools/sitting_alerts.py 2>&1 | tee "$LOGS/sitting-alerts.log" || echo "  [gap] the sitting alerts failed"
# The weekly review task in Asana (Chris, 22 December 2026): the week's alerts in
# full and the consultations open on our issues, rewritten each morning.
if [ "$SLOT" = morning ]; then
  python3 tools/sitting_alerts.py --asana || echo "  [gap] the alerts review task was not updated"
fi

# Supreme Court backfill, a daily drip on the morning slot until it is done.
if [ "$SLOT" = morning ] && [ ! -f data/ca-courts-backfill.done ]; then
  python3 tools/ca_courts.py --backfill --since 2010 --limit 150 --budget-seconds 900 2>&1 \
    | tee "$LOGS/ca-courts.log" || true
  if grep -q "^ca-courts: 0 judgment(s) read" "$LOGS/ca-courts.log" && ! grep -q "Norma\|\[gap\]" "$LOGS/ca-courts.log"; then
    date -u +%Y-%m-%dT%H:%MZ > data/ca-courts-backfill.done
    echo "Supreme Court backfill complete; the drip stops here."
  fi
fi

python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
