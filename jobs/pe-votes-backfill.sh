#!/bin/bash
# Peru's plenary votes 2006-2026 from the Congress's SICR scans on the Mac Mini,
# BY HAND (9 December 2026): tools/pe_sicr_votes.py reads each scanned vote PDF
# with Tesseract (spa, up to 4 cores), once, without archiving it, and stores a
# vote's positions only when they add up to the printed totals; a record that
# does not keeps its totals and is flagged untrusted, and every name it cannot
# match is a gap. Files read are not read again: run it until it says 0 left.
#
#   cd ~ && PERIOD=2021 JOB_TIMEOUT=14400 nohup ~/runner/parl-monitor/tools/mini_run.sh \
#     pe-votes-backfill >> ~/runner/logs/pe-votes-backfill.log 2>&1 &
#
#     PERIOD   the Congress: 2021 (2021-26), 2016, 2011 or 2006 (required);
#              newest first
#     MINUTES  clock for the reading (default 200)
#     WORKERS  Tesseract processes (default 4)
#     ROSTER_MINUTES  clock for the 2016 Congress's roster (default 120): the
#              register answers a proposal in ~25 s, so it fills over runs
#     REDO=1   read again the files with a vote that did not add up, or with
#              no vote read at all (the sideways 2022-23 scans) (after a
#              reader fix: READER_SINCE in tools/pe_sicr_votes.py; a file
#              this reader has read is not read again, so run it until it
#              says 0 to read); a vote that added up is never undone
#     ORDER=oldest  read the oldest files first (a redo's tail, which a
#              newest-first run's clock never reaches)
#     YEAR=2020  only that year's sessions (13 December 2026: the virtual
#              sittings of 2020 lie in the middle of their period)
#
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c): in a lane of
# its own, on a copy of the store; the lock only to merge and publish.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Peru SICR votes backfill}"
export PYTHONUNBUFFERED=1
case "${PERIOD:-}" in 2021|2016|2011|2006) ;; *) echo "PERIOD must be 2021, 2016, 2011 or 2006, not '${PERIOD:-}'"; exit 2 ;; esac
MINUTES="${MINUTES:-200}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
WORKERS="${WORKERS:-4}"
[[ "$WORKERS" =~ ^[1-4]$ ]] || { echo "WORKERS must be 1 to 4, not '$WORKERS'"; exit 2; }
ROSTER_MINUTES="${ROSTER_MINUTES:-120}"
[[ "$ROSTER_MINUTES" =~ ^[0-9]+$ ]] || { echo "ROSTER_MINUTES must be a number, not '$ROSTER_MINUTES'"; exit 2; }
case "${ORDER:-}" in "") order= ;; oldest) order=--oldest-first ;; *) echo "ORDER must be oldest or unset"; exit 2 ;; esac
case "${REDO:-}" in "") redo= ;; 1) redo=--redo-untrusted ;; *) echo "REDO must be 1 or unset"; exit 2 ;; esac
[[ "${YEAR:-}" =~ ^(20[0-9][0-9])?$ ]] || { echo "YEAR must be a year or unset, not '$YEAR'"; exit 2; }
python3 tools/raw_state.py --pull || exit 1
rc=0
r=0
python3 tools/pe_sicr_votes.py --period "$PERIOD" --workers "$WORKERS" \
  --budget-seconds $(( MINUTES * 60 )) $redo $order ${YEAR:+--year "$YEAR"} || r=$?
if [ "$r" -eq 3 ]; then echo "  [gap] pe-sicr-votes: files remain, or votes flagged or names gapped; what it read is saved"
elif [ "$r" -ne 0 ]; then rc=$r; fi
# The period's members from the Congress's bill register (SPLey for 2021),
# and every stored vote of the period that names one of them, linked
# (tools/pe_congress_roster.py): unique matches only, the rest stay as printed.
# 2016-2021 was two Congresses (2016 and 2020), each its own roster from the
# 2016-2021 bill register; the 2016 one reads ~4,800 proposals, resumable.
case "$PERIOD" in 2021) rosters="2021" ;; 2016) rosters="2020 2016" ;; 2011) rosters="2011" ;; 2006) rosters="2006" ;; *) rosters="" ;; esac
for p in $rosters; do
  r=0
  python3 tools/pe_congress_roster.py --period "$p" --relink --budget-seconds $(( ROSTER_MINUTES * 60 )) || r=$?
  if [ "$r" -eq 3 ]; then echo "  [gap] pe-congress-roster $p: proposals left to read, or printed names left unlinked (gaps table)"
  elif [ "$r" -ne 0 ]; then rc=$r; fi
done
# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
