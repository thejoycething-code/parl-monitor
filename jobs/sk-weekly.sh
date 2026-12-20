#!/bin/bash
# Slovakia weekly: members, prints, votes and interpellations of the
# Národná rada SR, and every member's position on the votes on our ground
# (tools/sk_rollcalls.py), then publish the raw archive and the store.
#
# Called by .github/workflows/sk-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh sk-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards. (Same pattern as
# jobs/au-weekly.sh on the australia branch.)
#
#     SK_RECLASSIFY=true    re-derive every stored SK print's, vote's and
#                           interpellation's areas, offline, before the pull
#                           (after a taxonomy-sk or watchlist-sk change)
#     SK_PUBLISH=false      collect only. The GitHub workflow sets it and
#                           publishes in its own steps, under the same
#                           condition as its commit step, as every store
#                           workflow there does (tests/test_workflow_guards.py
#                           StorePublishGuardTests). On the Mini, publishing is
#                           this script's last step, as mini_run.sh requires.
#
# Exit codes on the Mini. The collector exits 3 when it stored what it could
# and recorded gaps (in the gaps table and as [gap] lines in the log): that
# run is still published, and this script exits 0 so mini_run.sh commits the
# sidecars with it. Any other failure publishes NOTHING and exits non-zero: a
# half-written store is not worth a published store whose sidecar never got
# committed, and the next run re-reads whatever this one missed. With
# SK_PUBLISH=false the collector's exit code is passed straight through, so a
# gap turns the GitHub step red and the failure alert hears of it.
#
# The vote pages are slow (1.7 to 96 seconds each, measured 9 October 2026),
# so the collector stops reading them at 35 minutes (and the bill documents,
# SK6, at 10) and the next run resumes;
# everything else it reads in under a minute.
# mini_run: commit editions profiles briefs reviews
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped by db_state.py --push) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Slovakia weekly}"
if [ "${SK_RECLASSIFY:-}" = "true" ]; then
  python3 tools/sk_rollcalls.py --reclassify
  python3 tools/sk_chamber.py --reclassify
  python3 tools/country_petitions.py sk --reclassify
fi
rc=0
# SK6 (10 October 2026): the bill documents take the first 10 minutes of the
# old 45-minute positions budget, so the job's length is unchanged (the
# Mini's JOB_TIMEOUT and the workflow's are both an hour).
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 35 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
python3 tools/sk_rollcalls.py --doc-budget-seconds 600 --budget-seconds "$(bash tools/collector_budget.sh 2100 "$SECONDS" "$(( 900 + ${SK_CHAMBER_SECONDS:-300} ))")" || rc=$?
# The bills' stage at the Národná rada from Slov-Lex (tools/sk_slovlex.py, 21 October
# 2026, parity package 17): www.nrsr.sk answers a bot check since 20 October, so the
# Ministry of Justice's legislative portal gives each government bill's stage and
# result and each MP bill's print number. A few dozen requests, five minutes at most;
# a failure is a [gap] line, never the run's.
r=0
python3 tools/sk_slovlex.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
  echo "  [gap] the Slov-Lex step failed (exit $r); last week's rows stand"
fi
# What was said in the Národná rada (tools/sk_chamber.py, remaining speech
# coverage, 11 October 2026): the debate record of the last three weeks,
# speech by speech, before the edition so it carries "Said in the chamber".
# Time-boxed, never fatal, skipped on GitHub.
bash tools/chamber_step.sh sk "$SECONDS"
# Speeches since the debate record closed (15 November 2026): Parlament SR's
# automatic transcripts of the session video (tools/sk_parlamentsr.py), through
# the owner's keyed API (16 November 2026) at most 200 records a week (the
# reader keeps a ledger and stops at 190), never fatal, skipped on GitHub like
# the chamber step. The key SK_PARLAMENTSR_KEY is in ~/runner/env; exported
# here for this step if the file only assigns it (as hu-weekly does), never echoed.
if [ "${GITHUB_ACTIONS:-}" != "true" ]; then
  r=0
  if [ -z "${SK_PARLAMENTSR_KEY:-}" ] && [ -r "$HOME/runner/env" ]; then
    set -a
    # shellcheck disable=SC1091
    . "$HOME/runner/env"
    set +a
  fi
  # Since 17 November 2026 the week's speeches come from his export function
  # (tools/sk_parlamentsr_export.py: what changed since the last sync, no weekly
  # limit). Only when it reads nothing does the capped speeches function run.
  python3 tools/sk_parlamentsr_export.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the Parlament SR export step failed (exit $r); the capped speeches function instead"
    r=0
    # SK_PARLAMENTSR_SINCE=YYYY-MM-DD reads further back (still within the week's allowance).
    python3 tools/sk_parlamentsr.py ${SK_PARLAMENTSR_SINCE:+--since "$SK_PARLAMENTSR_SINCE"} --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
    if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
      echo "  [gap] the Parlament SR speeches step failed (exit $r)"
    fi
  fi
fi
# Positions the Kancelária NR SR sends us under the FOI Act (14 December 2026,
# tools/sk_foi_supplied.py): the PDFs committed under data/sk/foi-supplied/,
# checked against the open data's totals and stored as official supplied votes.
# It reads files only; nothing is asked of nrsr.sk. Never fatal.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/sk_foi_supplied.py \
    || echo "  [gap] sk-foi-supplied recorded gaps or failed; the next weekly reads again"
fi
# Positions owed since the vote pages closed (13 November 2026): the public
# mirror github.com/zltastopa/nrsr-dochadzka holds 765 of them but declares no
# licence (asked 7 November, its issue #1). --if-licensed asks GitHub for the
# licence only (one request) and, until an open one appears, records one gap
# line; the week it does, the backlog fills here (about a minute). Only after
# a clean collector run, never fatal.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/sk_positions_mirror.py --if-licensed --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the positions mirror step failed (exit $r)"
  fi
fi
# Slovak floor amendments after SloPal's end (src/amendtext_sk_floor.py): the
# Mini's copy of the NR SR stenographic record (jobs/sk-steno-backfill.sh).
SK_STENO_DIR="${RUNNER_HOME:-$HOME/runner}"
if [ -s "$SK_STENO_DIR/cache/sk-steno/train-00000-of-00001.parquet" ]; then
  export SK_STENO_PARQUET="$SK_STENO_DIR/cache/sk-steno/train-00000-of-00001.parquet"
  export SK_STENO_PYLIB="$SK_STENO_DIR/pylib/sk-steno"      # pyarrow, for that read only
fi
# What a vote is ON, not just its title (19 October 2026, tools/amendment_text.py):
# for votes that only name an amendment, minority proposal or motion, the committees' joint report (spoločná správa) of the print (src/amendtext_sk.py),
# matched with the country's taxonomy; a tier-1 term in the text's purpose adds its
# areas to the vote (amendment_text). After the collector and any reclassify,
# because it re-applies every cached match the collector's upsert reset. New
# reads within its budget; the rest wait a week (the backlog is read by
# jobs/amendtext-backfill.sh, AMENDTEXT_CC="sk"). Its failure (exit other
# than 0 or 3) is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc sk --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# The week ahead (src/agenda.py, tools/country_agenda.py): the agenda read
# into the store after the collector, so its bills match this week's store
# and the edition below shows it. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py sk || echo "  [gap] the week-ahead agenda step failed"
fi
# Court rulings (tools/country_courts.py, src/court_sources/sk.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into sk_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py sk --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] sk-courts recorded gaps or failed; the next run retries"
# Petitions (tools/country_petitions.py, src/petitions.py,
# src/petition_sources/sk.py; parity package 8, 21 October 2026): the
# public's collective comments (hromadné pripomienky) on Slov-Lex, with their
# supporter counts against the 500 that oblige a dispute meeting, before the
# edition. Slov-Lex, not nrsr.sk: it runs whatever the collector's exit code
# (the NR SR's bot check since 20 October). Never fatal: a failure is a
# [gap] line.
python3 tools/country_petitions.py sk || echo "  [gap] the petitions step failed"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh sk
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh sk
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  # The weekly edition (src/country_edition.py, tools/sk_monitor.py), to Chris
  # alone by DM, archived to editions/. Once a day: an edition already
  # committed for today is rewritten, not resent. A failed render never stops
  # the publish below.
  export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/sk-review-<date>.md instead of sending, and
  # jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
  if git ls-files --error-unmatch "editions/sk-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/sk_monitor.py --edition \
      || echo "  [gap] sk-monitor: the edition failed to render; the store is still published"
  else
    python3 tools/sk_monitor.py --edition --dm \
      || echo "  [gap] sk-monitor: the edition or its DM failed; the store is still published"
  fi
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the NRSR MP list of every term, every four weeks;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py sk \
    || echo "  [gap] member-service: sk not fully read; last run's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/sk/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py sk \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "${SK_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/sk.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country sk --send \
    || echo "  [gap] vote briefs failed for sk; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "sk-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "sk-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/sk_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc sk \
  || echo "  [gap] country-briefs failed for sk; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc sk \
  || echo "  [gap] debate packs failed for sk; last week's packs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
