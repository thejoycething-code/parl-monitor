#!/bin/bash
# Provinces backfill on the Mac Mini, BY HAND (9 October 2026). Backfills used
# to be dispatched to prov-weekly.yml on GitHub: 2,308 minutes in one week,
# against the 60-a-day bar for making the repo private. Same options as that
# dispatch form, same steps, same order; then the raw archive and the store.
#
#   cd ~ && PROVINCES="nb on" SINCE=2010-01-01 MINUTES=280 JOB_TIMEOUT=18000 \
#     nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
#     >> ~/runner/logs/prov-backfill.log 2>&1 &
#
#     PROVINCES       space-separated: ab sk bc mb on nb nl qc ns yt nt nu pe (required)
#     SINCE           votes backfill from this date (default 2010-01-01)
#     SPEECHES_SINCE  Hansard SPEECHES from this date instead of votes
#     REFRESH=1       PROVINCES mode only (11 November 2026): re-read days
#                     already read cleanly (--refresh), for a reader fix that
#                     finds what an earlier read missed (Nunavut's recorded
#                     votes, PR #602). Narrow it with SINCE or SPEECHES_SINCE.
#     MINUTES         one clock shared by the provinces (default 280; no cap
#                     here, but give mini_run.sh a JOB_TIMEOUT above it)
#     ONE_OFF         a named one-off instead of PROVINCES (13 October 2026):
#                       nb-56-4  New Brunswick 56-4 with the Legislative
#                                Library's members page (config/prov-nb-56-4/):
#                                the session's Journals from its first sitting
#                                (17 November 2009), so its 11 recorded votes
#                                are stored and resolved; the Hansard of 28 May
#                                2026 re-read in full; and the two days the
#                                legislatures corrected (NL 3 October 2022,
#                                complete; MB 10 May 2024, no sitting) re-read.
#                       cd ~ && ONE_OFF=nb-56-4 MINUTES=60 JOB_TIMEOUT=4800 \
#                         nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
#                         >> ~/runner/logs/prov-backfill.log 2>&1 &
#                       on-closure  Ontario's closure days re-read (16 October
#                                2026, PR #226): every sitting day whose stored
#                                division question has "Motion for closure on"
#                                is collected again with --refresh, so each
#                                closure sits on the bill it names (stage
#                                Closure); then Ontario's 5CA sheets.
#                       cd ~ && ONE_OFF=on-closure MINUTES=90 JOB_TIMEOUT=6600 \
#                         nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
#                         >> ~/runner/logs/prov-backfill.log 2>&1 &
#
#                       on-untrusted  Ontario's untrusted divisions re-read (10
#                                November 2026): every sitting day since 2025
#                                with a division whose positions failed the
#                                tally check (positions_ok=0, not "totals
#                                only", which no re-read can fix) is collected
#                                again with --refresh, one day at a time, as
#                                on-closure does; then Ontario's 5CA sheets.
#                                For the days read before the division-header
#                                fix of 8 November 2026 (#570).
#                       cd ~ && ONE_OFF=on-untrusted MINUTES=45 JOB_TIMEOUT=3600 \
#                         nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
#                         >> ~/runner/logs/prov-backfill.log 2>&1 &
#
#                       untrusted  every untrusted division in PROVINCES re-read
#                                (10 November 2026, after PR #592's reviewed
#                                facts and reader fixes): each sitting day with a
#                                division whose positions failed the tally check
#                                (not "totals only") is collected again with
#                                --refresh, as on-untrusted does for Ontario;
#                                then the provinces' 5CA sheets.
#                       cd ~ && ONE_OFF=untrusted PROVINCES="qc yt sk ns nl ab" MINUTES=120 \
#                         JOB_TIMEOUT=8400 nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
#                         >> ~/runner/logs/prov-backfill.log 2>&1 &
#
#                       on-v128  taxonomy v1.28: the Ontario Hansard day of 9 March
#                                2020 re-read, so the GO Transit speech's tags are
#                                re-derived; then Ontario's 5CA sheets.
#                       cd ~ && ONE_OFF=on-v128 MINUTES=20 JOB_TIMEOUT=2400 \
#                         nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
#                         >> ~/runner/logs/prov-backfill.log 2>&1 &
#
#                       nb-library  New Brunswick Hansard 2009-2016 from the
#                                Legislative Library's emailed PDFs (16 November
#                                2026), read from NB_LIBRARY_DIR (default
#                                ~/runner/nb-library-hansard, on the SSD; never
#                                data/raw, which keeps 30 days). Days read cleanly
#                                are skipped, so drop new PDFs in and run again.
#                                Then New Brunswick's 5CA sheets.
#                       cd ~ && ONE_OFF=nb-library MINUTES=60 JOB_TIMEOUT=4800 \
#                         nohup ~/runner/parl-monitor/tools/mini_run.sh prov-backfill \
#                         >> ~/runner/logs/prov-backfill.log 2>&1 &
#
#                       yt-archived  Yukon's owed Hansard days re-read from our
#                                own archived copies (13 December 2026,
#                                tools/prov_archived_hansard.py) in
#                                YT_ARCHIVE_DIR (default
#                                ~/runner/ca-yt-hansard-kept). Asks the site for
#                                nothing. Then Yukon's 5CA sheets.
#
#                       yt-parties  Yukon's party at the vote, from the list of
#                                Members at the front of the Hansards we hold
#                                (14 December 2026, tools/yt_party_lists.py), in
#                                YT_LISTS_DIR (default
#                                ~/runner/ca-yt-hansard-lists). Asks the site for
#                                nothing. Then Yukon's 5CA sheets.
#
#                       reattribute  The stored speeches that name nobody,
#                                asked again of PROVINCES' own resolvers after a
#                                reviewed fact is added (13 December 2026,
#                                tools/prov_reattribute.py). Fetches no Hansard.
#                                Then those provinces' 5CA sheets.
#
#                       pe-hansard-bills  Prince Edward Island's bills, with
#                                the readings heard, from the Hansards in our
#                                raw archive (16 December 2026). Fetches nothing.
#
#                       nt-hansard-bills  The same for the Northwest
#                                Territories, 2010 on, with sponsors.
#
#                       reviewed-votes  Stored votes settled by a newly reviewed
#                                division fact, where the site cannot be asked
#                                again (13 December 2026, Yukon,
#                                tools/prov_apply_reviewed.py). Fetches nothing.
#                                Then Yukon's 5CA sheets.
#
# A day or session read badly stays owed and is read again by the next run.
# Runs under the Mini's lock, so it queues behind (and holds up) the
# scheduled jobs: start long ones when the calendar is quiet.
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -o pipefail
cd "$(dirname "$0")/.."
# Its own heartbeat, never the weekly's: a backfill must not make a dead
# Provinces weekly look alive (tools/coverage.py ON_DEMAND).
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Provinces backfill}"
export PYTHONUNBUFFERED=1
case "${ONE_OFF:-}" in
  ""|nb-56-4|nb-library|on-closure|on-untrusted|untrusted|on-v128|qc-register|yt-archived|yt-parties|yt-hansard-votes|pe-hansard-bills|nt-hansard-bills|reattribute|reviewed-votes|bill-facts) ;;
  *) echo "ONE_OFF must be nb-56-4, nb-library, on-closure, on-untrusted, untrusted, on-v128, qc-register, yt-archived, yt-parties, yt-hansard-votes, pe-hansard-bills, nt-hansard-bills, reattribute, reviewed-votes or bill-facts, not '${ONE_OFF}'"; exit 2 ;;
esac
[ -n "${PROVINCES:-}" ] || [ -n "${ONE_OFF:-}" ] || { echo "PROVINCES is required (e.g. PROVINCES=\"nb on\")"; exit 2; }
MINUTES="${MINUTES:-280}"
[[ "$MINUTES" =~ ^[0-9]+$ ]] || { echo "MINUTES must be a number, not '$MINUTES'"; exit 2; }
if [ -n "${JOB_TIMEOUT:-}" ] && [ "$JOB_TIMEOUT" -lt $(( MINUTES * 60 + 600 )) ]; then
  echo "warning: JOB_TIMEOUT ${JOB_TIMEOUT}s is under the ${MINUTES}-minute clock plus publishing"
fi
python3 tools/raw_state.py --pull || exit 1

rc=0
# A reader that stored what it could and recorded gaps exits 3 (12 November
# 2026, Chris: "Fix 2"): the gaps stay in the gaps table and in this log, and
# the run still publishes, but it is not a failure. Until then every such
# run exited 1 after a good publish, sent a failure DM and counted as failed
# on the health DM (18 of 63 failed Mini runs, 5-12 November). Any other
# non-zero exit is still a failure.
gaps=0
step() {
  "$@"
  case $? in 0) ;; 3) gaps=1 ;; *) rc=1 ;; esac
}
if [ "${ONE_OFF:-}" = "nb-56-4" ]; then
  # New Brunswick 56-4 (docs/mac-mini.md, "New Brunswick 56-4"). Sittings
  # already read cleanly are skipped; the roster comes from
  # config/prov-nb-56-4/members.csv and the Library's index of recorded votes
  # is checked against the store (all 11 must be there).
  [ "$MINUTES" -ge 30 ] || { echo "ONE_OFF=nb-56-4 needs MINUTES of at least 30"; exit 2; }
  echo "one-off nb-56-4: ${MINUTES} minutes of clock"
  step python3 tools/prov_collect.py --prov nb --session 56-4 --since 2009-11-17 --until 2010-04-16 \
    --budget-seconds $(( MINUTES * 60 - 900 ))
  step python3 tools/prov_speeches.py --prov nb --session 61-2 --since 2026-05-28 --until 2026-05-28 \
    --budget-seconds 300
  step python3 tools/prov_collect.py --prov nl --session 50-1 --since 2022-10-03 --until 2022-10-03 \
    --no-bills --budget-seconds 300
  step python3 tools/prov_speeches.py --prov nl --session 50-1 --since 2022-10-03 --until 2022-10-03 \
    --budget-seconds 300
  step python3 tools/prov_speeches.py --prov mb --session 43-1 --since 2024-05-10 --until 2024-05-10 \
    --budget-seconds 300
  set -- nb nl mb
elif [ "${ONE_OFF:-}" = "nb-library" ]; then
  # New Brunswick 2009-2019 from the Library's PDFs (tools/nb_library_hansard.py).
  NB_LIBRARY_DIR="${NB_LIBRARY_DIR:-$HOME/runner/nb-library-hansard}"
  [ -d "$NB_LIBRARY_DIR" ] || { echo "no folder of Library PDFs at $NB_LIBRARY_DIR"; exit 2; }
  [ "$MINUTES" -ge 20 ] || { echo "ONE_OFF=nb-library needs MINUTES of at least 20"; exit 2; }
  echo "one-off nb-library: $(ls "$NB_LIBRARY_DIR"/*.pdf 2>/dev/null | wc -l | tr -d ' ') PDF(s) in $NB_LIBRARY_DIR, ${MINUTES} minutes of clock"
  if [ -n "${NB_LIBRARY_REREAD:-}" ]; then
    # Days already read, read again from the same PDFs (a reader fix): "FROM TO", both inclusive.
    read -r reread_since reread_until <<< "$NB_LIBRARY_REREAD"
    [ -n "$reread_until" ] || { echo "NB_LIBRARY_REREAD needs two dates: FROM TO"; exit 2; }
    step python3 tools/nb_library_hansard.py --dir "$NB_LIBRARY_DIR" --refresh --since "$reread_since" \
      --until "$reread_until" --budget-seconds $(( MINUTES * 60 - 600 ))
  fi
  step python3 tools/nb_library_hansard.py --dir "$NB_LIBRARY_DIR" --budget-seconds $(( MINUTES * 60 - 600 ))
  set -- nb
elif [ "${ONE_OFF:-}" = "yt-archived" ]; then
  # Yukon's owed days from the files the site served us in November (tools/prov_archived_hansard.py).
  YT_ARCHIVE_DIR="${YT_ARCHIVE_DIR:-$HOME/runner/ca-yt-hansard-kept}"
  [ -d "$YT_ARCHIVE_DIR" ] || { echo "no folder of archived Hansards at $YT_ARCHIVE_DIR"; exit 2; }
  echo "one-off yt-archived: Yukon's owed Hansard days from $YT_ARCHIVE_DIR"
  step python3 tools/prov_archived_hansard.py --prov yt --dir "$YT_ARCHIVE_DIR"
  set -- yt
elif [ "${ONE_OFF:-}" = "yt-parties" ]; then
  # Yukon's party at the vote from the Hansards' own lists of Members (tools/yt_party_lists.py).
  YT_LISTS_DIR="${YT_LISTS_DIR:-$HOME/runner/ca-yt-hansard-lists}"
  [ -d "$YT_LISTS_DIR" ] || { echo "no folder of archived Hansards at $YT_LISTS_DIR"; exit 2; }
  echo "one-off yt-parties: Yukon's party at the vote from $YT_LISTS_DIR"
  step python3 tools/yt_party_lists.py --dir "$YT_LISTS_DIR"
  set -- yt
elif [ "${ONE_OFF:-}" = "reviewed-votes" ]; then
  # Yukon's stored votes (or PROVINCES=pe or qc, those whose record prints no party), put through the check again with the newly
  # reviewed facts (tools/prov_apply_reviewed.py).
  reviewed_prov="${PROVINCES:-yt}"
  echo "one-off reviewed-votes: $reviewed_prov"
  step python3 tools/prov_apply_reviewed.py --prov "$reviewed_prov"
  set -- "$reviewed_prov"
elif [ "${ONE_OFF:-}" = "bill-facts" ]; then
  # Stages and sponsors for the stored bills that have none (tools/prov_bill_facts.py, 15 December 2026).
  # BILL_TEXTS=1 (sk, nl): the texts of the stored bills never read, instead.
  [ -n "${PROVINCES:-}" ] || { echo "ONE_OFF=bill-facts needs PROVINCES (sk, ns, nl, mb, bc, qc, nt, nu, pe; nb, on, yt to link only)"; exit 2; }
  echo "one-off bill-facts: ${PROVINCES}, ${MINUTES} minutes of clock"
  # shellcheck disable=SC2086
  step python3 tools/prov_bill_facts.py ${BILL_TEXTS:+--texts} --prov ${PROVINCES} --budget-seconds $(( MINUTES * 60 - 300 ))
  # shellcheck disable=SC2086
  set -- ${PROVINCES}
elif [ "${ONE_OFF:-}" = "yt-hansard-votes" ]; then
  # Yukon's recorded votes on days whose Votes and Proceedings the site refuses (tools/yt_hansard_votes.py,
  # 15 December 2026), from the Hansards in our own raw archive. No request to any site.
  step python3 tools/yt_hansard_votes.py
  set -- yt
elif [ "${ONE_OFF:-}" = "pe-hansard-bills" ]; then
  # Prince Edward Island's bills as the Clerk reads them in the Hansards in our own raw archive
  # (tools/pe_hansard_bills.py, 16 December 2026). No request to any site.
  step python3 tools/pe_hansard_bills.py
  set -- pe
elif [ "${ONE_OFF:-}" = "nt-hansard-bills" ]; then
  # The Northwest Territories' bills, readings and sponsors from the motions in the Hansards in our own raw
  # archive (tools/nt_hansard_bills.py, 16 December 2026). No request to any site.
  step python3 tools/nt_hansard_bills.py
  set -- nt
elif [ "${ONE_OFF:-}" = "reattribute" ]; then
  # Who spoke, asked again for the speeches that name nobody (tools/prov_reattribute.py).
  [ -n "${PROVINCES:-}" ] || { echo "ONE_OFF=reattribute needs PROVINCES"; exit 2; }
  echo "one-off reattribute: ${PROVINCES}"
  # shellcheck disable=SC2086
  step python3 tools/prov_reattribute.py --prov ${PROVINCES}
  # shellcheck disable=SC2086
  set -- ${PROVINCES}
elif [ "${ONE_OFF:-}" = "qc-register" ]; then
  # Quebec's untrusted divisions checked against the Assembly's own vote register (8 December 2026,
  # tools/qc_register.py): its record stored beside the PV annex's. The register outranks the annex
  # (Chris, 8 December 2026, "Use the register"): --apply gives every stored check its priority.
  echo "one-off qc-register: Quebec's untrusted divisions against the vote register"
  step python3 tools/qc_register.py --apply --untrusted
  set -- qc
elif [ "${ONE_OFF:-}" = "on-v128" ]; then
  # Taxonomy v1.28 (19 October 2026): "forced conversion*" is vetoed by
  # parking, so Catherine Fife's GO Transit speech of 9 March 2020 leaves
  # freedom of religion. Re-reading the day re-tags its speeches; then
  # Ontario's 5CA sheets.
  echo "one-off on-v128: Ontario Hansard of 9 March 2020 re-read"
  step python3 tools/prov_speeches.py --prov on --session 42-1 --since 2020-03-09 --until 2020-03-09 \
    --refresh --budget-seconds 600
  set -- on
elif [ "${ONE_OFF:-}" = "on-closure" ] || [ "${ONE_OFF:-}" = "on-untrusted" ] || [ "${ONE_OFF:-}" = "untrusted" ]; then
  if [ "${ONE_OFF}" = "untrusted" ]; then
    [ -n "${PROVINCES:-}" ] || { echo "ONE_OFF=untrusted needs PROVINCES"; exit 2; }
  else
    PROVINCES=on
  fi
  # The days come from the store BEFORE the re-read: on-closure, while a
  # closure's question still carries its "Motion for closure on" line;
  # on-untrusted, while the division is still positions_ok=0. A day not
  # reached within the clock stays as it was; running this again reads every
  # day still listed.
  DAYS=$(ONE_OFF="$ONE_OFF" PROVINCES="$PROVINCES" python3 - <<'PY'
import os
import sqlite3
db = sqlite3.connect("data/parl-monitor.db")
provs = os.environ.get("PROVINCES", "on").split()
if os.environ["ONE_OFF"] == "on-closure":
    where = "kind = 'recorded' and question like '%Motion for closure on%'"
else:
    # A "totals only" division (a dilatory motion: no names printed
    # anywhere) is untrusted by design; re-reading it changes nothing.
    # An asterisked division (one member's vote unknown, trusted for the
    # printed names) is still owed: a re-read may settle the missing name.
    where = ("((positions_ok = 0 and coalesce(tally_note, '') not like 'totals only%') "
             "or (positions_ok = 1 and tally_note like '*%'))")
    if os.environ["ONE_OFF"] == "on-untrusted":
        where += " and date >= '2025-01-01'"
marks = ",".join("?" * len(provs))
days = set(db.execute("select distinct prov, legislature || '-' || session, date from prov_divisions "
                      "where prov in (" + marks + ") and " + where, provs))
if os.environ["ONE_OFF"] == "untrusted":
    # A sitting kept a gap because a vote was called and not read has no
    # untrusted division to find it by (NWT, 3 June 2022: four called, three
    # read, all three trusted). Keys are <prov>-<legislature>-<session>-<date>.
    for p, key, d in db.execute("select prov, sitting_key, date from prov_sittings where status = 'gap' "
                                "and prov in (" + marks + ")", provs):
        parts = key.split("-")
        if key.startswith(p + "-") and len(parts) >= 6 and parts[1].isdigit() and parts[2].isdigit():
            days.add((p, parts[1] + "-" + parts[2], d))
for p, s, d in sorted(days, key=lambda r: (r[0], r[2], r[1])):
    print(p, s, d)
PY
) || { echo "could not list the ${ONE_OFF} days"; exit 1; }
  n=$(printf "%s\n" "$DAYS" | grep -c .)
  echo "one-off ${ONE_OFF}: $n day(s), ${MINUTES} minutes of clock"
  [ "$n" -gt 0 ] || { echo "no ${ONE_OFF} days in the store"; exit 1; }
  done_n=0
  while read -r prov sess day; do
    [ -n "$day" ] || continue
    if [ "$SECONDS" -ge $(( MINUTES * 60 - 600 )) ]; then
      echo "clock spent: $done_n of $n day(s) re-read; run again for the rest"; gaps=1; break
    fi
    if python3 tools/mini_yield.py; then
      echo "yielded the lock: $done_n of $n day(s) re-read; the rest on the next run"; gaps=1; break
    fi
    # Quebec's and Nova Scotia's rosters (1,083 member pages; profiles at a
    # 10-second crawl-delay) spend the whole 300 seconds before the day is
    # reached (10 November 2026: 21 days, records_read=0). Their members are
    # in the store already, so a re-read skips them.
    case "$prov" in qc|ns) roster_flag=--no-roster ;; *) roster_flag= ;; esac
    step python3 tools/prov_collect.py --prov "$prov" --session "$sess" --since "$day" --until "$day" \
      --refresh --no-bills $roster_flag --budget-seconds 300
    done_n=$(( done_n + 1 ))
  done <<< "$DAYS"
  echo "${ONE_OFF}: $done_n of $n day(s) re-read"
  set -- $PROVINCES
else
set -- $PROVINCES
PER=$(( MINUTES * 60 / $# ))
case "${REFRESH:-}" in "") refresh_flag= ;; 1) refresh_flag=--refresh; echo "REFRESH=1: days read before are read again" ;;
  *) echo "REFRESH must be 1 or unset, not '${REFRESH}'"; exit 2 ;; esac
if [ -n "${SPEECHES_SINCE:-}" ]; then
  [[ "$SPEECHES_SINCE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "SPEECHES_SINCE must be YYYY-MM-DD"; exit 2; }
  echo "speeches backfill: $# province(s) from $SPEECHES_SINCE, ${PER}s of clock each"
  for p in "$@"; do
    if python3 tools/mini_yield.py; then echo "yielded the lock before $p; the rest on the next run"; gaps=1; break; fi
    case "$p" in ab|sk|bc|mb|on|nb|nl|qc|ns|yt|nt|nu|pe) ;; *) echo "$p has no Hansard reader (ab sk bc mb on nb nl qc ns yt nt nu pe)"; rc=1; continue ;; esac
    step python3 tools/prov_speeches.py --prov "$p" --all-sessions --since "$SPEECHES_SINCE" $refresh_flag --budget-seconds "$PER"
  done
else
  SINCE="${SINCE:-2010-01-01}"
  [[ "$SINCE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "SINCE must be YYYY-MM-DD"; exit 2; }
  echo "backfill: $# province(s) from $SINCE, ${PER}s of clock each"
  for p in "$@"; do
    if python3 tools/mini_yield.py; then echo "yielded the lock before $p; the rest on the next run"; gaps=1; break; fi
    case "$p" in ab|sk|bc|mb|on|nb|nl|qc|ns|yt|nt|nu|pe) ;; *) echo "$p is not a built province (ab sk bc mb on nb nl qc ns yt nt nu pe)"; rc=1; continue ;; esac
    step python3 tools/prov_collect.py --prov "$p" --all-sessions --since "$SINCE" $refresh_flag --budget-seconds "$PER"
  done
fi
fi
# The 5CA sheets of the backfilled provinces, as the workflow does.
# Not the Northwest Territories or Nunavut (13 November 2026): consensus
# legislatures have no 5CA (evidence lists only), and prov_5ca.py exits 1 for
# them, which failed every backfill that read nt or nu after a good publish.
for p in "$@"; do
  case "$p" in ab|sk|bc|mb|on|nb|nl|qc|ns|yt|pe) ;; *) continue ;; esac
  python3 tools/prov_5ca.py --prov "$p" --all || rc=1
done

# The archive before the store; both merge, never clobber.
python3 tools/raw_state.py --push || rc=1
python3 tools/db_state.py --push || rc=1
if [ "$gaps" -eq 1 ]; then
  echo "  [gap] gaps were recorded (gaps table, lines above); a day read badly stays owed for the next run. Not a failure."
fi
exit $rc
