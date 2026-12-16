#!/bin/bash
# Canada backfill on the Mac Mini, BY HAND (9 October 2026): the one-off and
# repair parts of ca-weekly.yml's dispatch form, which cost 296 GitHub minutes
# in one week. Same options, same steps, same order; then the raw archive and
# the store. The weekly's own collection and its petition judge are NOT run
# here: the Tuesday weekly does those.
#
#   cd ~ && CA_OLDER_SESSIONS="43-2 43-1" CA_OLDER_PETITIONS=true JOB_TIMEOUT=14400 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh ca-backfill \
#     >> ~/runner/logs/ca-backfill.log 2>&1 &
#
#     CA_BACKFILL=true          the one-off backfill (44-1 divisions, 45-1 Hansard
#                               and petitions below the highest held, the Gazette)
#     CA_ROLLCALL_SESSIONS="…"  re-tag and fetch roll-calls (no Hansard)
#     CA_OLDER_SESSIONS="…"     earlier sessions: divisions, bills, Senate, Hansard
#     CA_BILL_SESSIONS="…"      bills only: types, dates, stages, every sponsor
#     CA_OLDER_PETITIONS=true   ...and their presented petitions (~105 min for three)
#     CA_GAZETTE_SINCE=YYYY-MM-DD   Gazette back to this date
#     CA_GAZETTE_FORGET="p1-2011-*" Gazette issues to drop and re-read (globs)
#     CA_FEDERAL_BACKFILL="senate committees courts senate-committees reports"
#                               (one part a run; the last two: CA_PART_SECONDS, default 2700)
#     CA_REFRESH_MEMBERS=true   repair names/parties/ridings from the rosters
#     CA_SENATE_JOURNALS="40-3 41-1 41-2"  Senate recorded votes before 2016 from the
#                               Journals of the Senate (tools/ca_senate_journals.py)
#     CA_SPEECH_PARTY=true      the party each speaker held that day (tools/ca_speech_party.py;
#                               offline, and run at the end of every backfill anyway)
#     CA_RETAG=true             retag stored rows under the current taxonomy, then
#                               re-gate the cached amendment text (offline)
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Canada backfill}"
export PYTHONUNBUFFERED=1
on() { [ "${1:-}" = "true" ] || [ "${1:-}" = "1" ]; }
if ! on "${CA_BACKFILL:-}" && [ -z "${CA_ROLLCALL_SESSIONS:-}${CA_OLDER_SESSIONS:-}${CA_GAZETTE_SINCE:-}${CA_FEDERAL_BACKFILL:-}${CA_SENATE_JOURNALS:-}${CA_BILL_SESSIONS:-}" ] \
   && ! on "${CA_REFRESH_MEMBERS:-}" && ! on "${CA_RETAG:-}" && ! on "${CA_SPEECH_PARTY:-}"; then
  echo "nothing asked for: set CA_BACKFILL, CA_BILL_SESSIONS, CA_OLDER_SESSIONS, CA_ROLLCALL_SESSIONS, CA_GAZETTE_SINCE,"
  echo "CA_FEDERAL_BACKFILL, CA_SENATE_JOURNALS, CA_REFRESH_MEMBERS, CA_SPEECH_PARTY or CA_RETAG (see the head of this script)"
  exit 2
fi
python3 tools/raw_state.py --pull || exit 1

rc=0
if on "${CA_BACKFILL:-}"; then
  python3 tools/ca_rollcalls.py --session 44-1 || rc=1
  python3 tools/ca_hansard.py --session 45-1 --backfill --limit 200 --budget-seconds 2700 || rc=1
  python3 tools/ca_petitions.py --backfill --limit 1400 --budget-seconds 2700 || rc=1
  python3 tools/ca_gazette.py --since 2025-05-26 --budget-seconds 2400 || rc=1
fi
for s in ${CA_ROLLCALL_SESSIONS:-}; do
  python3 tools/ca_rollcalls.py --session "$s" --no-bills || rc=1
  python3 tools/ca_senate.py --session "$s" || rc=1
done
for s in ${CA_BILL_SESSIONS:-}; do
  python3 tools/ca_rollcalls.py --session "$s" --bills-only || rc=1
done
for s in ${CA_OLDER_SESSIONS:-}; do
  python3 tools/ca_rollcalls.py --session "$s" || rc=1
  python3 tools/ca_senate.py --session "$s" || rc=1
done
for s in ${CA_SENATE_JOURNALS:-}; do
  python3 tools/ca_senate_journals.py --session "$s" --budget-seconds 3000 || rc=1
done
for s in ${CA_OLDER_SESSIONS:-}; do
  python3 tools/ca_hansard.py --session "$s" --limit 400 --budget-seconds 1800 || rc=1
done
if on "${CA_OLDER_PETITIONS:-}"; then
  for s in ${CA_OLDER_SESSIONS:-}; do
    python3 tools/ca_petitions.py --session "$s" --limit 6000 --budget-seconds 4500 || rc=1
  done
fi
if [ -n "${CA_GAZETTE_SINCE:-}" ]; then
  set -f   # the globs are for SQLite, not the shell
  python3 tools/ca_gazette.py --since "$CA_GAZETTE_SINCE" --budget-seconds 3000 \
    ${CA_GAZETTE_FORGET:+--forget $CA_GAZETTE_FORGET} || rc=1
  set +f
fi
case " ${CA_FEDERAL_BACKFILL:-} " in *" senate "*)
  python3 tools/ca_senate_debates.py --backfill --limit 400 --budget-seconds 2700 || rc=1 ;; esac
case " ${CA_FEDERAL_BACKFILL:-} " in *" committees "*)
  # One clock across the sessions, newest first, as on GitHub.
  end=$((SECONDS + 2700))
  for s in 44-1 43-2 43-1 42-1 41-2 41-1 40-3; do
    left=$((end - SECONDS)); [ "$left" -lt 180 ] && { echo "  clock spent before $s; the next run carries on"; break; }
    python3 tools/ca_committees.py --session "$s" --limit 400 --budget-seconds "$left" || rc=1
  done ;; esac
# The Senate's committees and both chambers' committee reports before the
# current Parliament (15 December 2026): the weekly reads 45-1 only. One clock
# a part, newest session first; a meeting or report already held is not asked
# again, so a re-run carries on.
case " ${CA_FEDERAL_BACKFILL:-} " in *" senate-committees "*)
  end=$((SECONDS + ${CA_PART_SECONDS:-2700}))
  for s in 44-1 43-2 43-1 42-1 41-2; do
    left=$((end - SECONDS)); [ "$left" -lt 180 ] && { echo "  clock spent before $s; the next run carries on"; break; }
    python3 tools/ca_senate_committees.py --session "$s" --limit 500 --budget-seconds "$left" || rc=1
  done ;; esac
case " ${CA_FEDERAL_BACKFILL:-} " in *" reports "*)
  end=$((SECONDS + ${CA_PART_SECONDS:-2700}))
  for s in 44-1 43-2 43-1 42-1 41-2 41-1 40-3; do
    left=$((end - SECONDS)); [ "$left" -lt 180 ] && { echo "  clock spent before $s; the next run carries on"; break; }
    python3 tools/ca_committee_reports.py --session "$s" --limit 500 --budget-seconds "$left" || rc=1
  done ;; esac
case " ${CA_FEDERAL_BACKFILL:-} " in *" courts "*)
  python3 tools/ca_courts.py --backfill --since 2010 --limit 200 --budget-seconds 2700 || rc=1 ;; esac
if on "${CA_REFRESH_MEMBERS:-}"; then python3 tools/ca_hansard.py --refresh-members || rc=1; fi
# The retag, then the amendment-text re-gate (20 October 2026): the retag adds
# the collector's areas under the new taxonomy (its trust check sets aside
# the areas a division's motion text supplied, tools/ca_retag.py
# amendment_areas); the re-gate then matches every cached motion again under
# the same taxonomy, offline (--limit 0), and unions what passes the ledger
# gate, as the weekly does after its collectors. Only after a retag that ran:
# a refused retag wrote nothing, and the weekly re-applies anyway. Exit 3 is
# "re-applied, with gaps recorded".
if on "${CA_RETAG:-}"; then
  if python3 tools/ca_retag.py; then
    python3 tools/amendment_text.py --cc ca --limit 0 || [ $? -eq 3 ] || rc=1
  else
    rc=1
  fi
fi

# The speeches stored above, or new votes, may settle a speaker's party of the day. No request.
python3 tools/ca_speech_party.py || rc=1

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
exit $rc
