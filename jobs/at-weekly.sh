#!/bin/bash
# Austria weekly: members, Verhandlungsgegenstände and Klub votes of the
# Nationalrat and the Bundesrat (tools/at_rollcalls.py), then publish the raw
# archive and the store.
#
# Called by .github/workflows/at-weekly.yml and, on the Mac Mini, by
# tools/mini_run.sh at-weekly. One script, two callers. Both callers fetch
# the store first and commit data/ afterwards.
#
#     AT_RECLASSIFY=true    re-derive every stored AT item's and division's
#                           areas (and the Landtage's), offline, before the pull
#                           (after a taxonomy-de or watchlist-at change)
#     AT_PUBLISH=false      collect only. The GitHub workflow sets it and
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
# AT_PUBLISH=false the collector's exit code is passed straight through, so a
# gap turns the GitHub step red and the failure alert hears of it.
#
# THE EDITION (10 October 2026): after the collector, the Austrian weekly
# edition (tools/at_monitor.py, src/country_edition.py) is rendered to
# editions/at-monitor-<date>.md and DMed to Chris alone. Once a day: an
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
# The heartbeat (source_runs, stamped by db_state.py --push) is keyed on the
# workflow's name; on the Mini there is no GITHUB_WORKFLOW, so name it here or
# the coverage watch would never see the Mini's runs.
export GITHUB_WORKFLOW="${GITHUB_WORKFLOW:-Austria weekly}"
if [ "${AT_RECLASSIFY:-}" = "true" ]; then
  python3 tools/country_petitions.py at --reclassify
  python3 tools/country_gov_docs.py at --reclassify
  python3 tools/at_rollcalls.py --reclassify
  python3 tools/at_chamber.py --reclassify
  python3 tools/at_landtage.py --reclassify
fi
rc=0
# The collector's budget is what the job's limit leaves after the publish and
# the later steps, at most 45 minutes (tools/collector_budget.sh): a fixed
# budget plus the Mini's 15-minute store upload overran the hour (10 October).
# The 300 s kept back is the Landtage step's below.
python3 tools/at_rollcalls.py --budget-seconds "$(bash tools/collector_budget.sh 2700 "$SECONDS" 900)" || rc=$?
# What was said and asked in the chamber (tools/at_chamber.py, parity layer 5):
# time-boxed to what is left of the hour, never fatal, skipped on GitHub.
bash tools/chamber_step.sh at "$SECONDS"
# What a vote is ON, not just its title (19 October 2026, tools/amendment_text.py):
# for votes that only name an amendment, minority proposal or motion, the motion's or amendment's own item and document on parlament.gv.at (src/amendtext_at.py),
# matched with the country's taxonomy; a tier-1 term in the text's purpose adds its
# areas to the vote (amendment_text). After the collector and any reclassify,
# because it re-applies every cached match the collector's upsert reset. New
# reads within its budget; the rest wait a week (the backlog is read by
# jobs/amendtext-backfill.sh, AMENDTEXT_CC="at"). Its failure (exit other
# than 0 or 3) is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  r=0
  python3 tools/amendment_text.py --cc at --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" || r=$?
  if [ "$r" -ne 0 ] && [ "$r" -ne 3 ]; then
    echo "  [gap] the amendment text step failed (exit $r); last week's reads stand"
  fi
fi
# The Landtage (tools/at_landtage.py, AT6, 12 October 2026): seven of the nine
# Land parliaments' documents into atl_*, before the edition that shows them
# in its own section, and Vienna's Gemeinderat (12 October 2026: 23 INFODAT
# pages, 28 s). At most five minutes (a week's read is under two minutes);
# exit 3 (gaps) or any failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/at_landtage.py --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
    || echo "  [gap] the Landtage step recorded gaps or failed; the edition shows what was read"
fi
# Forward regional agendas (tools/regional_agenda_step.sh, 16 October 2026):
# the regional parliaments' upcoming plenary and committee agendas, orders of
# the day and session calendars into regional_agenda, for the countdown. At
# most five minutes (kept back from the collector's budget above); a region
# not read is a [gap] line and keeps its stored rows, never the run's.
bash tools/regional_agenda_step.sh at "$SECONDS"
# The week ahead (src/agenda.py, tools/country_agenda.py): the agenda read
# into the store after the collector, so its bills match this week's store
# and the edition below shows it. Its failure is a [gap] line, never the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_agenda.py at || echo "  [gap] the week-ahead agenda step failed"
fi
# Petitions and consultations (tools/country_petitions.py, src/petitions.py):
# this country's open petitions, initiatives and consultations read into the
# store before the edition, which shows the new ones on our ground, the
# thresholds crossed and the deadlines. Its failure is a [gap] line, never
# the run's.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_petitions.py at || echo "  [gap] the petitions step failed"
fi
# Ministers and departments (tools/pull_intl_ministers.py, src/intl_ministers.py,
# 29 October 2026): who holds each government post, for /at/ministers.html.
# robots.txt asked for every request, 2.5 s apart; a refused or unreadable
# list is a [gap] that keeps the stored rows and marks nobody gone (exit 3).
# At most five minutes of what the hour leaves; never fatal.
python3 tools/pull_intl_ministers.py at --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] at-ministers recorded gaps or failed; the Ministers page shows the last read"
# Court rulings (tools/country_courts.py, src/court_sources/at.py; parity
# package 6, 21 October 2026): the constitutional or supreme court's new
# decisions into at_rulings, before the edition, which shows those on our
# ground. At most five minutes of what the hour leaves
# (tools/collector_budget.sh); robots.txt asked for every request; exit 3
# is gaps recorded. Never fatal: a failure is a [gap] line.
python3 tools/country_courts.py at --budget-seconds "$(bash tools/collector_budget.sh 300 "$SECONDS")" \
  || echo "  [gap] at-courts recorded gaps or failed; the next run retries"
# Government consultations and publications (tools/gov_docs_step.sh,
# tools/country_gov_docs.py, src/gov_docs.py, 16 October 2026): this
# country's government consultations and publications on our ground into
# gov_docs, before the edition, so the countdown's deadline rows are this
# week's. Never fatal: a source that failed is a [gap] line and a gaps row.
bash tools/gov_docs_step.sh at
# Secondary legislation (tools/secondary_leg_step.sh, src/secondary_leg.py,
# 19 October 2026): regulations on our ground and their stages, after
# gov docs (which it mirrors), so comment and disallowance deadlines are
# this week's countdown rows. Never fatal. Since 27 October 2026 it also
# reads BGBl Teil II's Verordnungen and their texts from RIS itself
# (src/secondary_leg_sources/at.py): at most about 45 requests, 2 s apart,
# well inside the step's five minutes. This job's slot (Saturdays 03:00
# London, 04:00 Vienna, ops/launchd) is inside RIS-IT Support's hours (a
# weekend); a run outside them (a manual weekday run, GitHub's backup) skips
# the RIS read, logged, and the next run in the window catches up.
bash tools/secondary_leg_step.sh at
# The edition, from the store just collected (not when the collector failed
# outright: a half-read week is not worth a DM).
export SLACK_DM_USER_ID="${SLACK_DM_USER_ID:-U05LJP0BT61}"
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  TODAY=$(date +%Y-%m-%d)
  # THE REVIEW WINDOW (src/edition_review.py, config/edition-review.yaml): with the
  # review on, --dm writes reviews/at-review-<date>.md instead of sending, and
  # jobs/edition-publish.sh sends the edition, honouring the review, at the window's end.
  if git ls-files --error-unmatch "editions/at-monitor-$TODAY.md" >/dev/null 2>&1; then
    echo "edition for $TODAY already committed: rewriting it, not resending the DM"
    python3 tools/at_monitor.py --edition || echo "  [gap] the edition failed to render"
  else
    python3 tools/at_monitor.py --edition --dm || echo "  [gap] the edition or its DM failed"
  fi
fi
# Member intelligence (tools/member_intel.py, src/member_intel.py): committee functions, the parlament.gv.at Filter API, two requests,
# and the declared interests (§ 9 BezBegrBVG lists of both chambers, two more; 23 October 2026: Chris,
# 'source the data where we are short'),
# into mi_groups / mi_interests before the profiles read them. A failure is a
# [gap] line; last week's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_intel.py at \
    || echo "  [gap] member-intel: at not fully read; last week's rows kept"
fi
# Length of service (tools/member_service.py, src/member_service.py): every period each
# member has sat, from each member's biography on parlament.gv.at (one request a member, every four weeks);
# (the tool skips a read that is not due), before the profiles and vote pages read it.
# A failure is a [gap] line; last run's rows stand and the store is still published.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_service.py at \
    || echo "  [gap] member-service: at not fully read; last run's rows kept"
fi
# Member profiles (tools/member_profiles.py, src/member_profiles.py): profiles/at/
# rewritten from the store just collected and committed with it; never posted
# or DMed. A failure is a [gap] line and never costs the store.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/member_profiles.py at \
    || echo "  [gap] member-profiles: the profiles failed to render; the store is still published"
fi
if [ "${AT_PUBLISH:-true}" = "false" ]; then
  exit "$rc"
fi
# Same-day vote briefs (tools/country_vote_briefs.py, src/country_vote_brief.py):
# this country's watched and tier-1 votes not briefed yet, written to
# data/briefs/ and sent in one DM to Chris alone, de-duplicated in
# data/vote-briefs/at.json (committed with data/). Never stops the run.
if [ "$rc" -eq 0 ] || [ "$rc" -eq 3 ]; then
  python3 tools/country_vote_briefs.py --country at --send \
    || echo "  [gap] vote briefs failed for at; the next run retries"
fi
if [ "$rc" -ne 0 ] && [ "$rc" -ne 3 ]; then
  echo "at-rollcalls failed (exit $rc); nothing published"
  exit "$rc"
fi
[ "$rc" -eq 3 ] && echo "at-rollcalls recorded gaps; publishing what it stored"
# Campaign brief drafts (tools/country_briefs.py, src/country_briefs.py): a
# draft RF4 brief in briefs/ for each new watched or tier-1 bill, NOT READY
# until its stances are confirmed in config/at_stance.yaml; unedited briefs
# are refreshed. Offline, from the store as it stands; sends nothing. A
# failure is a [gap] line and never costs the store.
python3 tools/country_briefs.py --cc at \
  || echo "  [gap] country-briefs failed for at; last week's briefs stand"
# Debate packs (tools/country_debate_packs.py, src/country_packs_auto.py, 21
# October 2026): a pack in data/packs/ for each big date or watched bill on
# this country's countdown in the next fortnight, in its language with an
# English staff summary (summary.md), refreshed while the debate is ahead.
# Offline, from the store as it stands; sends nothing, no social clips. A
# failure is a [gap] line and never costs the store.
python3 tools/country_debate_packs.py --cc at \
  || echo "  [gap] debate packs failed for at; last week's packs stand"
# The archive before the store: a store that cites payloads the archive
# lacks is the worse of the two failures. Both merge, never clobber.
python3 tools/raw_state.py --push || RAW_PUSH_FAILED=1   # never skips the store push (11 Nov 2026: hu-weekly)
python3 tools/db_state.py --push
[ -z "${RAW_PUSH_FAILED:-}" ] || exit 1
