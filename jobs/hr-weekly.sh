#!/bin/bash
# Croatia weekly: members, session agendas and recorded votes of the
# Hrvatski sabor (tools/hr_rollcalls.py), then publish the raw archive and
# the store.
#
# Called by .github/workflows/hr-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh hr-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards; publishing is this script's
# own last step, as mini_run.sh requires.
#
#     HR_RECLASSIFY=true    re-derive every stored HR item's and vote's
#                           areas, offline, before the pull (after
#                           config/taxonomy-hr.yaml or watchlist-hr changes)
#     HR_PUBLISH=false      collect only; the GitHub workflow publishes in
#                           its own steps, under its commit step's condition
#
# Exit codes. The collector exits 3 when it stored what it could and recorded
# gaps (in the gaps table and as [gap] lines in the log): that run is still
# published, and this script exits 0 so the caller commits the sidecars with
# it. Any other failure publishes NOTHING and exits non-zero.
#
# THE FIRST RUN reads the whole 11th Sabor: 30 minutes from the laptop on
# 9 October 2026, inside the 45-minute budget. If the site is slower, the
# budget stores the newest votes and discloses the rest, which drain on the
# following runs. A normal week is the two latest sessions' agendas and the
# handful of votes held since.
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
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Croatia weekly}"
if [ "${HR_RECLASSIFY:-}" = "true" ]; then
  python3 tools/hr_rollcalls.py --reclassify
  python3 tools/hr_chamber.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# 20 October 2026: 300 s more held back for the agenda and committee-seat
# steps below (sabor.hr answers in 4 to 10 s a page; about 50 pages).
python3 tools/hr_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" "$(( ${HR_TRANSCRIPT_SECONDS:-600} + ${HR_CHAMBER_SECONDS:-300} + 300 ))")" || rc=$?
# What was said in the Sabor (tools/hr_chamber.py, remaining speech coverage,
# 11 October 2026): the newest transcripts, speech by speech, before the
# edition so it carries "Said in the chamber", and before the party history
# below, which then finds those pages already read (the chamber step stores
# their party sightings too). Time-boxed, never fatal, skipped on GitHub.
bash tools/chamber_step.sh hr "$SECONDS"
# The week ahead (src/agenda.py, tools/country_agenda.py, src/agendas/hr.py,
# 20 October 2026): the committee sittings the Sabor has announced, with each
# sitting's agenda and the bills it names, and the plenary days the session
# is convened for, into country_agenda after the collector (so the bills
# match this week's store) and before the edition, whose countdown and
# sitting-days line read them. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py hr || echo "  [gap] the week-ahead agenda step failed"
fi
# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /hr/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py hr --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] hr-ministers recorded gaps or failed; the Ministers page shows the last read"
# Court rulings (tools/country_courts.py, src/court_sources/hr.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into hr_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py hr --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] hr-courts recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh hr
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal.
bash tools/secondary_leg_step.sh hr
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  # The weekly edition (src/country_edition.py, tools/hr_monitor.py), to Chris
  # alone by DM, archived to editions/. Once a day: an edition already
  # committed for today is rewritten, not resent. A failed render never stops
  # the publish below.
  export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/hr-review-<date>.md instead of sending, and
  # jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
  if git ls-files --error-unmatch "editions/hr-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/hr_monitor.py --edition \
      || echo "  [gap] hr-monitor: the edition failed to render; the store is still published"
  else
    python3 tools/hr_monitor.py --edition --dm \
      || echo "  [gap] hr-monitor: the edition or its DM failed; the store is still published"
  fi
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from the Sabor's member lists of the 10th and 11th sazivi, every four weeks, and since 21 October 2026 each current member's page for seat dates;
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py hr \
    || echo "  [gap] member-service: hr not fully read; last run's rows kept"
fi
# Committee seats (tools/member_intel.py hr, src/member_intel.py, 20 October
# 2026): every Sabor committee's chair, deputy chair and members from its own
# page (30 requests, robots.txt asked), into mi_groups before the profiles
# read them. A failure is a [gap] line; last week's rows stand.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_intel.py hr \
    || echo "  [gap] member-intel: hr not fully read; last week's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/hr/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  # X6: party history from the Sabor's transcripts (tools/hr_party_history.py),
  # newest first under its own clock (ten minutes: the workflow's hour also holds
  # the collector); the profiles read what it has stored. The first reads of the
  # 11th Sabor's ~950 transcripts drain over a few weeks.
  python3 tools/hr_party_history.py --budget-seconds "${HR_TRANSCRIPT_SECONDS:-600}" \
    || echo "  [gap] hr-party-history: transcripts not all read; the rest drain next run"
  python3 tools/member_profiles.py hr \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "${HR_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/hr.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country hr --send \
    || echo "  [gap] vote briefs failed for hr; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "hr-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "hr-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/hr_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc hr \
  || echo "  [gap] country-briefs failed for hr; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc hr \
  || echo "  [gap] debate packs failed for hr; last week's packs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
