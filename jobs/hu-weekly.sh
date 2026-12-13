#!/bin/bash
# Hungary weekly: the Magyar Közlöny (official gazette), every new issue's
# contents (tools/hu_gazette.py); since 20 October 2026 the Országgyűlés's
# own record through its W-API (tools/hu_rollcalls.py) and the amendments its
# votes name; then the Hungarian edition, then publish the raw archive and
# the store.
#
# Called by .github/workflows/hu-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh hu-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     HU_RECLASSIFY=true    re-derive every stored entry's areas, offline,
#                           before the pull (after config/taxonomy-hu.yaml or
#                           config/watchlist-hu.yaml changes), and karzat's
#                           (HU7) and the W-API's papers and votes with them
#
# The first run backfills the 43rd term from 9 May 2026: about 150 issues,
# one PDF each at one request every 2 s (about 60 MB, ten minutes). The
# budget (30 minutes) stops it cleanly, oldest first, and the next run
# resumes from the store. Later weeks read the RSS feed and the week's five
# or so new issues.
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero.
#
# THE EDITION: after the collector, the Hungarian edition
# (tools/hu_monitor.py, src/country_edition.py) is rendered to
# editions/hu-monitor-<date>.md and DMed to Chris alone. Once a day: an
# edition already committed for today is rewritten, not resent. Its failure
# is a [gap] line and never costs the store.
#
# mini_run: commit editions profiles briefs reviews
# Collects OUTSIDE the writers' lock (tools/mini_run.sh step 0c, 14 November
# 2026): in a lane of its own, on a copy of the store; the lock only to merge
# and publish (tools/collect_save.sh). MINI_COLLECT=0 runs it the old way.
# mini_run: collect-outside-lock
set -eo pipefail
cd "$(dirname "$0")/.."
# The heartbeat (source_runs, stamped when the store is published) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Hungary weekly}"
# THE W-API TOKEN (21 October 2026). ~/runner/env holds HU_WAPI_TOKEN as a
# plain assignment, and tools/mini_run.sh sources that file without exporting
# it, so the 21 October run's collectors saw no token ("HU_WAPI_TOKEN is not
# set") although the Mini has one. Exported here for this job's steps only,
# read from the file with set -a and never echoed; on GitHub the secret is
# already in the environment.
if [ -z "${HU_WAPI_TOKEN:-}" ] && [ -z "${GITHUB_ACTIONS:-}" ] && [ -r "$HOME/runner/env" ]; then
  set -a
  # shellcheck disable=SC1091
  . "$HOME/runner/env"
  set +a
fi
if [ "${HU_RECLASSIFY:-}" = "true" ]; then
  python3 tools/hu_gazette.py --reclassify
  # karzat's papers and votes (HU7), when loaded: the same terms, offline.
  python3 tools/hu_karzat_backfill.py --reclassify
  python3 tools/hu_rollcalls.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 30 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
python3 tools/hu_gazette.py --budget-seconds "$(bash tools/collector_budget.sh 1800 "$SECONDS" 2100)" || rc=$?
# The Országgyűlés's own record through its W-API (20 October 2026,
# tools/hu_rollcalls.py, src/hu_wapi.py; HU1): members, sitting days, the
# recorded votes day by day with every member's position, and the term's
# papers with their events; and each member's record of every term since
# 1990 (kepviselo, about 200 requests the first run, at most 7 minutes of the
# step; a handful a week after). The token is HU_WAPI_TOKEN (~/runner/env on
# the Mini, the Actions secret on GitHub) and is never printed. Within its own
# budget: the first runs drain the term from 9 May 2026 (about 1,400
# requests at one a second), later weeks read the week. Without the token, or
# met by the CAPTCHA (GitHub's runners are not covered by the Office's IP
# exception for the Mini), it records a gap and the gazette is still
# published; any other failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/hu_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 1200 "$SECONDS" 300)" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] hu-rollcalls failed (exit $r); the votes stored so far stand"
  fi
fi
# The public votes pages (tools/hu_felicitas.py, src/hu_felicitas.py; 13
# November 2026): while the W-API refuses our access code (HTTP 401 since 4
# November), the votes and who voted yes, no and abstain come from the JSON
# service behind www.parlament.hu/web/guest/szavazasok, which needs no token
# and answers the Mini. It only fills: a vote the W-API stored with its
# positions is left alone, so with the W-API back it costs one request. Since
# 15 November 2026 it also lists the term's papers (reading the record and
# events of those on our ground) and reads the members' records that are due;
# the speeches and sitting days come the same way in tools/hu_chamber.py. At
# most ten minutes of what the hour leaves; never fatal. Skipped (one line, no
# request) when the W-API collector read the members today (18 November 2026:
# the pages timed out on every request and starved the speeches step).
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/hu_felicitas.py --budget-seconds "$(bash tools/collector_budget.sh 600 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] hu-felicitas failed (exit $r); the votes stored so far stand"
  fi
fi
# The sitting broadcasts' captions (tools/hu_captions.py, 13 December 2026): speeches and announced vote totals,
# provisional, for sitting days the official record does not cover (parlament.hu behind its CAPTCHA). YouTube only.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/hu_captions.py --budget-seconds "$(bash tools/collector_budget.sh 900 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] hu-captions failed (exit $r); the official record stands"
  fi
fi
# What an amendment vote is ON (tools/amendment_text.py, src/amendtext_hu.py):
# the amendment's PDF beside its paper (the link the W-API gives), its
# purpose from "Módosító javaslat" to "Indokolás", matched with taxonomy-hu;
# a tier-1 term in the purpose adds its areas to the vote. After the
# collector, because it re-applies every cached match the collector's upsert
# reset. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc hu --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# The sitting days into the shared agenda (src/agendas/hu.py, from the store
# the collector just wrote; no second request). Never fatal.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py hu || echo "  [gap] hu-agenda: the sitting days were not mapped"
fi
# What was said in the Országgyűlés (tools/hu_chamber.py, parity package 11,
# 21 October 2026): the W-API's speech lists and texts (felszolalasok,
# felszolalas) of the sitting days in the window, each speech matched on its
# own words, before the edition. Time-boxed to what is left of the hour (at
# most ten minutes; the gazette's budget above keeps 600 s back for it),
# drained a day at a time; never fatal, skipped on GitHub
# (tools/chamber_step.sh).
bash tools/chamber_step.sh hu "$SECONDS"
# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /hu/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py hu --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] hu-ministers recorded gaps or failed; the Ministers page shows the last read"
# Court rulings (tools/country_courts.py, src/court_sources/hu.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into hu_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py hu --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] hu-courts recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh hu
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh hu
# The edition, from the store just collected (not when the collector failed
# outright: a half-read week is not worth a DM).
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/hu-review-<date>.md instead of sending, and
  # jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
  if git ls-files --error-unmatch "editions/hu-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/hu_monitor.py --edition || echo "  [gap] the edition failed to render"
  else
    python3 tools/hu_monitor.py --edition --dm || echo "  [gap] the edition or its DM failed"
  fi
fi
# Declared economic interests (tools/member_intel.py hu, src/member_registers.py
# fetch_hu, 21 October 2026, UK-parity package 8): Part C of the members' own
# declarations, the searchable PDFs on www.parlament.hu (the family members'
# declarations are never published), into mi_interests before the profiles
# read them. A PDF is read once (about four minutes for 22 MB), then a week
# costs one request. A failure is a [gap] line; last week's rows stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_intel.py hu \
    || echo "  [gap] member-intel: hu not fully read; last week's rows kept"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the store, no fetch: since 20 October 2026 every term
# since 1990 from each member's kepviselo record (hu_mandates, read by
# tools/hu_rollcalls.py step 1b, once a term or when a member takes or leaves
# a seat), so the profiles and vote pages give first elected, terms served and
# years of service; the current term's mandate for a member not read yet.
# (The tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py hu \
    || echo "  [gap] member-service: hu not fully read; last run's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/hu/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py hu \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/hu.json (committed with data/), shared with the daily
# job's W-API reader (src/vote_brief_sources.HU, 21 October 2026). The first
# pass seeds silently. Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country hu --send \
    || echo "  [gap] vote briefs failed for hu; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "hu-gazette failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "hu-gazette recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/hu_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc hu \
  || echo "  [gap] country-briefs failed for hu; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc hu \
  || echo "  [gap] debate packs failed for hu; last week's packs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
