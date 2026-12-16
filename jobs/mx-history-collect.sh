#!/bin/bash
# Mexico history, the work: the Chamber of Deputies' earlier legislatures
# (13 November 2026: Chris, "Let's do an extra two history runs", thread
# "Restore Mexico speeches and questions"). Deputies, iniciativas, every
# recorded vote and each deputy's position, by tools/mx_rollcalls.py
# --legislature, newest legislature first: the LXV (2021-24), then the LXIV
# (2018-21). Votes are read oldest first inside a legislature and a vote
# already read is never asked again, so each run carries on where the last
# one stopped.
#
# Called by .github/workflows/mx-history.yml only: diputados.gob.mx refuses
# UK addresses, the Mini's too, so the Mini's nightly history drain cannot
# read Mexico. The Mini dispatches the workflow and holds its lock while it
# runs (jobs/mx-history-backfill.sh), as it does for the weekly.
#
#     MX_HISTORY_SECONDS  the run's clock for all legislatures (default 2700)
#     MX_HISTORY_LEGS     which legislatures, in order (default "65 64"); "63 62
#                         61" for 2009-18 (18 November 2026: Chris, "Fetch me
#                         2009-18"), read from the Gaceta's vote tables since
#                         SITL has none (mx_rollcalls.pull_gaceta_history):
#                         about 20 requests a vote, so ~130 votes a 45-minute run
#     MX_HISTORY_SHARD    K/N: read only the votes whose number is K mod N, so
#                         N runs go side by side (15 November 2026: Chris,
#                         "Can we run these side by side"). Shard 0 also reads
#                         the deputies and iniciativas; the others leave them.
#
# Exit 0 when it stored what it could (gaps are [gap] lines and rows in the
# gaps table); non-zero only when a legislature's reader failed outright.
set -eo pipefail
cd "$(dirname "$0")/.."
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Mexico history}"
BUDGET="${MX_HISTORY_SECONDS:-2700}"
LEGS="${MX_HISTORY_LEGS:-65 64}"
extra=()
if [ -n "${MX_HISTORY_SHARD:-}" ]; then
  extra=(--shard "$MX_HISTORY_SHARD")
  case "$MX_HISTORY_SHARD" in 0/*) ;; *) extra+=(--no-members --no-iniciativas) ;; esac
  echo "mx-history: shard $MX_HISTORY_SHARD"
fi
# SPEECHES (7 December 2026: Chris, "build an mx-chamber speeches backfill on
# the Mini ... across four or so threads"): MX_HISTORY_WHAT=speeches reads the
# Crónica's unread sittings back to 2018 (tools/mx_chamber.py, the same reader
# as the fortnightly weekly) with no per-run cap, only the clock; with
# MX_HISTORY_SHARD=K/N each run reads the sittings whose id's CRC-32 is K mod
# N. Shard 0 alone keeps the remembered indexes (data/mx-chamber-state.json):
# the others read from a copy, so side-by-side stages never write the same
# file.
if [ "${MX_HISTORY_WHAT:-votes}" = "speeches" ]; then
  args=(--budget-seconds "$BUDGET" --max-docs 5000)
  if [ -n "${MX_HISTORY_SHARD:-}" ]; then
    args+=(--shard "$MX_HISTORY_SHARD")
    case "$MX_HISTORY_SHARD" in
      0/*) ;;
      *) tmp_state=$(mktemp); cp data/mx-chamber-state.json "$tmp_state" 2>/dev/null || echo '{}' > "$tmp_state"
         args+=(--state "$tmp_state") ;;
    esac
  fi
  rc=0
  python3 tools/mx_chamber.py "${args[@]}" || rc=$?
  if [ "$rc" -eq 3 ]; then
    echo "  [gap] mx-history: speeches recorded gaps; kept what it stored"; rc=0
  fi
  exit "$rc"
fi
# PROPOSICIONES (10 December 2026: Chris, "keep going across all threads to
# solve gaps"): MX_HISTORY_WHAT=proposiciones reads the Gaceta's older day
# issues back to 2018 (tools/mx_gaceta.py --backlog-only) on the run's whole
# clock; MX_HISTORY_SHARD=K/N takes the days whose ordinal is K mod N.
if [ "${MX_HISTORY_WHAT:-votes}" = "proposiciones" ]; then
  args=(--backlog-only --backlog-seconds "$BUDGET")
  [ -n "${MX_HISTORY_SHARD:-}" ] && args+=(--shard "$MX_HISTORY_SHARD")
  # legislatures naming 61 (16 December 2026): back to the LXI's first day,
  # whose anexos are archived raw and stay owed until their layout is read.
  case " ${MX_HISTORY_LEGS:-} " in *" 61 "*) args+=(--floor 2009-09-01) ;; esac
  rc=0
  python3 tools/mx_gaceta.py "${args[@]}" || rc=$?
  if [ "$rc" -eq 3 ]; then
    echo "  [gap] mx-history: proposiciones recorded gaps; kept what it stored"; rc=0
  fi
  exit "$rc"
fi
failed=0
for leg in $LEGS; do
  left=$(( BUDGET - SECONDS ))
  if [ "$left" -lt 120 ]; then
    echo "mx-history: clock spent; legislature $leg and later wait for the next run"
    break
  fi
  echo "mx-history: legislature $leg, ${left}s left"
  rc=0
  python3 tools/mx_rollcalls.py --legislature "$leg" --budget-seconds "$left" "${extra[@]}" || rc=$?
  if [ "$rc" -eq 3 ]; then
    echo "  [gap] mx-history: legislature $leg recorded gaps; kept what it stored"
  elif [ "$rc" -ne 0 ]; then
    echo "mx-history: legislature $leg failed (exit $rc)"
    failed=$rc
  fi
done
# Length of service now that older legislatures are in the store (no fetch).
# Shard 0 only when side by side: the same rows from every shard would only
# be merged over each other.
case "${MX_HISTORY_SHARD:-0/1}" in
  0/*) python3 tools/member_service.py mx \
         || echo "  [gap] member-service: mx not fully read; last run's rows kept" ;;
esac
exit "$failed"
